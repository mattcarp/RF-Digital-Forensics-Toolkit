#!/usr/bin/env python3
"""
RF Backend Service: SDR IQ -> Spectrum -> WebSocket

- FastAPI REST:
  - GET /api/status
  - POST /api/tune { freqHz, sampleRate, gain, antenna? }
- WebSocket:
  - /ws/spectrum  (JSON frames ~20 FPS)
    - initial message includes protocol meta and dataTestId to aid Playwright

Device strategy:
- Try SoapySDR (driver=sdrplay). If unavailable or errors, fall back to simulator.
- Keeps logs; do not remove prints (valuable for later debugging).

Run:
  python -m uvicorn rf_backend.app:app --reload --host 0.0.0.0 --port 8000

Dependencies:
  fastapi, uvicorn[standard], numpy
  Optional: SoapySDR (for real hardware)

Note:
- First slice prioritizes a working spectrum path (real or simulated).
- Future: add raw IQ WS, audio path, reconnection, presets persistence, etc.
"""
from __future__ import annotations

import asyncio
import math
import os
import time
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict, Any

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRouter
from pydantic import BaseModel, Field, field_validator

# ------------------------------------------------------------------------------
# State / Models
# ------------------------------------------------------------------------------

DEFAULT_SAMPLE_RATE = 2_000_000  # 2 MHz to start; scale up later
DEFAULT_CENTER_FREQ = 156_800_000  # Marine CH16 as default center (Hz)
DEFAULT_GAIN_DB = 40.0
DEFAULT_NFFT = 4096
SPECTRUM_FPS = 20  # target frames per second
DATA_TEST_ID = "spectrum-ws-protocol-v1"  # for e2e tests

class TuneRequest(BaseModel):
    freqHz: int = Field(..., ge=1_000, le=2_000_000_000)
    sampleRate: int = Field(DEFAULT_SAMPLE_RATE, ge=100_000, le=10_000_000)
    gain: float = Field(DEFAULT_GAIN_DB, ge=0.0, le=60.0)
    antenna: Optional[str] = None

    @field_validator("freqHz")
    def _round_freq(cls, v: int) -> int:
        # Round to Hz; could add channelization rules here
        return int(v)

@dataclass
class Tuning:
    center_freq: int = DEFAULT_CENTER_FREQ
    sample_rate: int = DEFAULT_SAMPLE_RATE
    gain_db: float = DEFAULT_GAIN_DB
    antenna: Optional[str] = None

    def to_status(self) -> Dict[str, Any]:
        return dict(
            device="auto (SoapySDR sdrplay or simulator)",
            sample_rate=self.sample_rate,
            center_freq=self.center_freq,
            gain=self.gain_db,
            antenna=self.antenna or "auto"
        )

# ------------------------------------------------------------------------------
# SDR Device Abstraction
# ------------------------------------------------------------------------------

class SoapySDRDevice:
    def __init__(self):
        self.ok = False
        self.err: Optional[str] = None
        self.sdr = None
        self.stream = None
        self._rx_chan = 0
        try:
            import SoapySDR  # type: ignore
            from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32  # noqa: F401
            self.SoapySDR = SoapySDR
        except Exception as e:
            self.err = f"SoapySDR import failed: {e}"
            print(f"⚠️ SoapySDR unavailable: {self.err}")
            return

        try:
            # Prefer SDRplay driver. If unavailable, let Soapy pick default.
            print("🔍 Probing SoapySDR for sdrplay...")
            self.sdr = self.SoapySDR.Device(dict(driver="sdrplay"))
            self.ok = True
            print("✅ Connected to SDR via SoapySDR (driver=sdrplay)")
        except Exception as e:
            self.err = f"SoapySDR device open failed: {e}"
            self.ok = False
            print(f"⚠️ SoapySDR device open failed: {self.err}")

    def configure(self, tuning: Tuning) -> bool:
        if not self.ok or self.sdr is None:
            return False
        try:
            SOAPY_SDR_RX = self.SoapySDR.SOAPY_SDR_RX
            print(f"🔧 Setting sample rate: {tuning.sample_rate}")
            self.sdr.setSampleRate(SOAPY_SDR_RX, self._rx_chan, tuning.sample_rate)
            print(f"🔧 Setting center freq: {tuning.center_freq}")
            self.sdr.setFrequency(SOAPY_SDR_RX, self._rx_chan, tuning.center_freq)
            print(f"🔧 Setting gain: {tuning.gain_db} dB")
            self.sdr.setGain(SOAPY_SDR_RX, self._rx_chan, float(tuning.gain_db))
            if tuning.antenna:
                print(f"🔧 Setting antenna: {tuning.antenna}")
                self.sdr.setAntenna(SOAPY_SDR_RX, self._rx_chan, tuning.antenna)
            return True
        except Exception as e:
            self.err = f"SoapySDR configure failed: {e}"
            print(f"⚠️ {self.err}")
            return False

    def start_stream(self) -> bool:
        if not self.ok or self.sdr is None:
            return False
        try:
            SOAPY_SDR_RX = self.SoapySDR.SOAPY_SDR_RX
            SOAPY_SDR_CF32 = self.SoapySDR.SOAPY_SDR_CF32
            if self.stream is None:
                self.stream = self.sdr.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
                self.sdr.activateStream(self.stream)
            print("▶️ SoapySDR stream activated")
            return True
        except Exception as e:
            self.err = f"SoapySDR start_stream failed: {e}"
            print(f"⚠️ {self.err}")
            return False

    def read_samples(self, num_samples: int) -> Optional[np.ndarray]:
        """
        Return complex64 vector of samples, or None on error.
        """
        if not self.ok or self.sdr is None or self.stream is None:
            return None
        try:
            buff = np.empty(num_samples, dtype=np.complex64)
            # Soapy returns into real buffer; use a view as float32*2
            sr = self.sdr.readStream(self.stream, [buff], num_samples)
            if sr.ret > 0:
                return buff[:sr.ret]
            return None
        except Exception as e:
            self.err = f"SoapySDR read_samples failed: {e}"
            print(f"⚠️ {self.err}")
            return None

    def close(self):
        try:
            if self.sdr and self.stream:
                self.sdr.deactivateStream(self.stream)
                self.sdr.closeStream(self.stream)
                print("⏹️ SoapySDR stream closed")
        except Exception:
            pass

class SpectrumSource:
    """
    Provides spectrum frames from either a real SDR device or a simulator.
    """
    def __init__(self):
        self.tuning = Tuning()
        self.soapy = SoapySDRDevice()
        self.nfft = DEFAULT_NFFT
        self.window = np.hanning(self.nfft).astype(np.float32)
        self._sim_phase = 0.0

        if self.soapy.ok:
            if not self.soapy.configure(self.tuning):
                print("⚠️ Soapy configure failed; using simulator")
            elif not self.soapy.start_stream():
                print("⚠️ Soapy start failed; using simulator")

    def set_tuning(self, t: Tuning):
        self.tuning = t
        if self.soapy.ok:
            if not self.soapy.configure(self.tuning):
                print("⚠️ Failed to apply tuning on SDR (continuing)")

    def _real_spectrum(self) -> Optional[List[float]]:
        # Aim to read 2*nfft samples to get stable snapshot
        need = max(self.nfft * 2, 8192)
        samples = self.soapy.read_samples(need)
        if samples is None or len(samples) < self.nfft:
            return None
        # Simple windowed FFT -> dB
        frame = samples[: self.nfft]
        xw = frame * self.window
        spec = np.fft.fftshift(np.fft.fft(xw, n=self.nfft))
        psd = 20.0 * np.log10(np.maximum(np.abs(spec), 1e-12))
        # Normalize around ~ -100..0 dB for UI friendliness
        psd = np.real(psd).astype(np.float32)
        return psd.tolist()

    def _sim_spectrum(self) -> List[float]:
        """
        Generate a plausible spectrum with noise floor and a few peaks near
        marine/aviation-ish locations (bins are not absolute frequency-locked).
        """
        bins = self.nfft
        # Base noise around -100 dB with small variation
        noise = -100.0 + (np.random.rand(bins).astype(np.float32) * 3.0)
        # Peaks positions (fractions of bins)
        peaks = [
            0.30,  # CH16
            0.20,  # aviation
            0.60,  # DMR
            0.80,  # emergency
        ]
        self._sim_phase += 0.02  # drift a bit over time
        for p in peaks:
            center = int((p + 0.01 * math.sin(self._sim_phase)) * bins) % bins
            width = bins // 200  # narrow-ish peak
            height = 20.0 + 10.0 * np.random.rand()
            start = max(0, center - width)
            end = min(bins, center + width)
            noise[start:end] += np.hanning(end - start) * height
        return noise.tolist()

    def get_spectrum(self) -> List[float]:
        if self.soapy.ok:
            spec = self._real_spectrum()
            if spec is not None:
                return spec
        # Fallback
        return self._sim_spectrum()

    # ---------- IQ generation (real or simulator) ----------
    def _sim_iq(self, num_samples: int) -> np.ndarray:
        """
        Generate complex64 IQ samples for simulator mode.
        Produces a few narrow-band tones on top of a low noise floor.
        """
        sr = float(self.tuning.sample_rate)
        t = np.arange(num_samples, dtype=np.float32) / sr
        sig = np.zeros(num_samples, dtype=np.complex64)

        # A few drifted tones within the passband
        tone_offsets = [0.0, 0.12, -0.18]  # as fractions of Nyquist
        for off in tone_offsets:
            f = off * (sr * 0.5)
            phase = 2.0 * math.pi * (self._sim_phase % 1.0)
            # Complex exponential tone
            tone = np.exp(1j * (2.0 * math.pi * f * t + phase)).astype(np.complex64)
            sig += 0.3 * tone
            self._sim_phase += 0.0007

        # Add complex Gaussian noise
        noise = (np.random.randn(num_samples).astype(np.float32) + 1j * np.random.randn(num_samples).astype(np.float32)) * 0.05
        sig += noise.astype(np.complex64)
        return sig

    def get_iq_samples(self, num_samples: int) -> np.ndarray:
        """
        Return complex64 IQ samples of length num_samples.
        Uses real SoapySDR stream if available; otherwise a simulator.
        """
        if self.soapy.ok and self.soapy.stream is not None:
            samples = self.soapy.read_samples(num_samples)
            if samples is not None and len(samples) >= num_samples:
                return samples[:num_samples]
            # Fall through to simulator if read failed/short
        return self._sim_iq(num_samples)

# ------------------------------------------------------------------------------
# FastAPI App
# ------------------------------------------------------------------------------

app = FastAPI(title="RF Backend", version="0.1.0", docs_url="/api/docs", openapi_url="/api/openapi.json")

# CORS for local dev and frontend app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix="/api", tags=["rf"])

SOURCE = SpectrumSource()

@app.get("/api/status")
def get_status():
    """
    Status similar to phantom mock, but reflecting current tuning/device.
    """
    return {
        "status": "active",
        "backend": "RF-Backend",
        "version": app.version,
        "sdr": SOURCE.tuning.to_status(),
        "location": {
            "name": "Victoria, Gozo, Malta",
            "lat": 36.0444,
            "lon": 14.2406,
            "elevation": 147,
        },
        "mission": {
            "active": True,
            "mode": "single_mission",
        },
        "driver": {
            "soapy_ok": SOURCE.soapy.ok,
            "soapy_err": SOURCE.soapy.err,
        },
        "timestamp": int(time.time() * 1000),
    }

@app.post("/api/tune")
def post_tune(req: TuneRequest):
    """
    Update tuning. Applies to SDR if available; otherwise simulator uses it for metadata.
    """
    print(f"🎛️ TUNE -> freq={req.freqHz} Hz, sr={req.sampleRate}, gain={req.gain} dB, ant={req.antenna or 'auto'}")
    new_t = Tuning(center_freq=req.freqHz, sample_rate=req.sampleRate, gain_db=req.gain, antenna=req.antenna)
    SOURCE.set_tuning(new_t)
    return {"status": "ok", "applied": asdict(new_t)}

# ------------------------------------------------------------------------------
# WebSocket: /ws/spectrum
# ------------------------------------------------------------------------------

@app.websocket("/ws/spectrum")
async def ws_spectrum(ws: WebSocket):
    await ws.accept()
    try:
        # Initial protocol hello for Playwright selectors
        await ws.send_json({
            "type": "hello",
            "protocol": "spectrum-json-v1",
            "dataTestId": DATA_TEST_ID,
            "center_freq": SOURCE.tuning.center_freq,
            "sample_rate": SOURCE.tuning.sample_rate,
            "nfft": SOURCE.nfft,
            "timestamp": int(time.time() * 1000),
        })
        frame_dt = 1.0 / float(SPECTRUM_FPS)
        while True:
            bins = SOURCE.get_spectrum()
            msg = {
                "type": "spectrum",
                "center_freq": SOURCE.tuning.center_freq,
                "sample_rate": SOURCE.tuning.sample_rate,
                "bins": bins,
                "timestamp": int(time.time() * 1000),
            }
            await ws.send_json(msg)
            await asyncio.sleep(frame_dt)
    except WebSocketDisconnect:
        # Client disconnected; normal case
        pass
    except Exception as e:
        # Keep logs for troubleshooting
        print(f"⚠️ WS /ws/spectrum error: {e}")
        try:
            await ws.close()
        except Exception:
            pass

# ------------------------------------------------------------------------------
# WebSocket: /ws/iq (binary interleaved int16 I/Q frames)
# ------------------------------------------------------------------------------

@app.websocket("/ws/iq")
async def ws_iq(ws: WebSocket):
    await ws.accept()
    try:
        FRAME_SAMPLES = 8192  # samples per frame
        await ws.send_json({
            "type": "hello",
            "protocol": "iq-int16-v1",
            "dataTestId": DATA_TEST_ID,
            "center_freq": SOURCE.tuning.center_freq,
            "sample_rate": SOURCE.tuning.sample_rate,
            "frame_samples": FRAME_SAMPLES,
            "format": {"sample_type": "int16", "layout": "interleaved_iq", "endianness": "le"},
            "timestamp": int(time.time() * 1000),
        })

        while True:
            iq = SOURCE.get_iq_samples(FRAME_SAMPLES)  # complex64
            # Normalize and clip to [-1, 1] then convert to int16 interleaved I,Q
            i = np.clip(np.real(iq), -1.0, 1.0)
            q = np.clip(np.imag(iq), -1.0, 1.0)
            interleaved = np.empty(i.size * 2, dtype=np.int16)
            interleaved[0::2] = (i * 32767.0).astype(np.int16)
            interleaved[1::2] = (q * 32767.0).astype(np.int16)

            await ws.send_bytes(interleaved.tobytes())

            # Pace frames approximately in real-time
            await asyncio.sleep(FRAME_SAMPLES / float(SOURCE.tuning.sample_rate))
    except WebSocketDisconnect:
        # Client disconnected; normal case
        pass
    except Exception as e:
        print(f"⚠️ WS /ws/iq error: {e}")
        try:
            await ws.close()
        except Exception:
            pass

# ------------------------------------------------------------------------------
# Graceful shutdown
# ------------------------------------------------------------------------------

@app.on_event("shutdown")
def _shutdown():
    try:
        SOURCE.soapy.close()
    except Exception:
        pass

if __name__ == "__main__":
    import uvicorn
    # Allow overriding port if needed; default 8000 to match frontend expectations.
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("rf_backend.app:app", host="0.0.0.0", port=port, reload=True)
