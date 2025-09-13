#!/usr/bin/env python3
"""
Quick FM listen from SDRplay (macOS)
- Uses SoapySDR to read IQ from SDRplay
- Proper WBFM demod (quadrature method)
- Saves WAV to /tmp and plays via afplay

Usage:
  python3 tools/sdrplay_fm_listen.py [FREQ_MHZ] [DURATION_SEC]

Examples:
  python3 tools/sdrplay_fm_listen.py           # defaults to 89.7 MHz, 3s
  python3 tools/sdrplay_fm_listen.py 103.7 5   # Magic Malta for 5 seconds
"""

import sys
import subprocess
import numpy as np
from scipy import signal
from pathlib import Path

DEFAULT_FREQ_MHZ = 89.7    # Bay Radio
DEFAULT_DURATION = 3       # seconds (kept small to avoid large buffers)
SAMPLE_RATE = 2_400_000    # 2.4 MS/s -> clean decimation to 48 kHz
AUDIO_RATE = 48_000


def ensure_tools():
    """Check for required services/tools and provide guidance if missing."""
    # Check SDRplay API service is running (best-effort)
    try:
        svc = subprocess.run(
            ["pgrep", "-f", "sdrplay_apiService"], capture_output=True, text=True
        )
        if not svc.stdout.strip():
            print("⚠️  SDRplay API Service not running.")
            print("   Start it with (you may be prompted for password):")
            print("   sudo /Library/SDRplayAPI/3.15.1/bin/sdrplay_apiService &\n")
    except Exception:
        pass

    # Check SoapySDRUtil finds SDRplay (best-effort)
    try:
        soapy = subprocess.run(["SoapySDRUtil", "--find"], capture_output=True, text=True)
        if soapy.returncode != 0 or ("SDRplay" not in soapy.stdout and "driver=sdrplay" not in soapy.stdout):
            print("⚠️  SoapySDR did not list an SDRplay device.")
            print("   Install/verify drivers:")
            print("   brew install soapysdr soapysdrplay3")
            print("   Then re-run this script.\n")
    except FileNotFoundError:
        print("❌ SoapySDR utilities not found. Install with: brew install soapysdr soapysdrplay3\n")


def capture_iq(freq_hz: int, duration_s: int) -> np.ndarray:
    """Capture complex64 IQ from SDRplay using SoapySDR."""
    try:
        import SoapySDR
        from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32
    except Exception as e:
        print(f"❌ Python SoapySDR module missing or failed to import: {e}")
        print("   Install with: python3 -m pip install SoapySDR\n")
        raise

    # Open SDRplay device
    args = dict(driver="sdrplay")
    dev = SoapySDR.Device(args)

    # Configure
    dev.setSampleRate(SOAPY_SDR_RX, 0, SAMPLE_RATE)
    dev.setFrequency(SOAPY_SDR_RX, 0, freq_hz)

    # Optional gains (comment out if causing issues on your unit)
    try:
        dev.setGain(SOAPY_SDR_RX, 0, "RFGR", 40)  # RF gain
        dev.setGain(SOAPY_SDR_RX, 0, "IFGR", 30)  # IF gain
    except Exception:
        pass

    # Stream
    stream = dev.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
    dev.activateStream(stream)

    total = SAMPLE_RATE * duration_s
    buf_size = 8192
    out = np.empty(total, dtype=np.complex64)
    filled = 0

    try:
        while filled < total:
            chunk = min(buf_size, total - filled)
            buff = np.zeros(chunk, dtype=np.complex64)
            sr = dev.readStream(stream, [buff], chunk)
            if sr.ret > 0:
                out[filled:filled+sr.ret] = buff[:sr.ret]
                filled += sr.ret
            else:
                # Short pause to avoid tight error loop
                pass
        return out
    finally:
        dev.deactivateStream(stream)
        dev.closeStream(stream)


def demodulate_wbfm(iq: np.ndarray) -> np.ndarray:
    """WBFM demodulation (quadrature method) -> 48 kHz mono float32."""
    # Quadrature demod (instantaneous frequency)
    quad = iq[1:] * np.conj(iq[:-1])
    demod = np.angle(quad)

    # Low-pass to ~15 kHz audio
    nyq = SAMPLE_RATE / 2.0
    b, a = signal.butter(6, 15_000/nyq, btype='low')
    audio = signal.filtfilt(b, a, demod)

    # Decimate to 48 kHz
    decim = int(SAMPLE_RATE // AUDIO_RATE)
    audio_48k = signal.decimate(audio, decim, ftype='iir', zero_phase=True)

    # De-emphasis (50 µs, Europe)
    tau = 50e-6
    f_c = 1.0 / (2.0 * np.pi * tau)
    w_c = 2.0 * np.pi * f_c / AUDIO_RATE
    b_de = [1 - np.exp(-w_c)]
    a_de = [1, -np.exp(-w_c)]
    audio_de = signal.lfilter(b_de, a_de, audio_48k)

    # Normalize
    if np.max(np.abs(audio_de)) > 0:
        audio_de = audio_de / np.max(np.abs(audio_de)) * 0.9

    return audio_de.astype(np.float32)


def save_wav_and_play(samples: np.ndarray, path: Path) -> None:
    import wave
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)  # int16
        w.setframerate(AUDIO_RATE)
        pcm = (np.clip(samples, -1, 1) * 32767).astype(np.int16)
        w.writeframes(pcm.tobytes())

    print(f"✅ Saved audio: {path}")
    try:
        subprocess.run(["afplay", str(path)], check=True)
        print("✅ Playback complete")
    except Exception:
        print("⚠️  Failed to auto-play via afplay. Open the WAV manually.")


def main():
    freq_mhz = float(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FREQ_MHZ
    duration_s = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_DURATION

    print("=" * 60)
    print("🔊 SDRplay FM Quick Listen (macOS)")
    print("=" * 60)
    print(f"📻 Frequency: {freq_mhz:.3f} MHz")
    print(f"⏱️  Duration: {duration_s} s")

    ensure_tools()

    freq_hz = int(freq_mhz * 1e6)

    print("\n📡 Capturing IQ from SDRplay...")
    iq = capture_iq(freq_hz, duration_s)

    print("🔧 Demodulating WBFM...")
    audio = demodulate_wbfm(iq)

    out = Path("/tmp/sdrplay_fm.wav")
    print("🎵 Writing WAV and playing...")
    save_wav_and_play(audio, out)

    print("\n🎉 If you heard audio, SDRplay is working!")
    print("   Try a different station if needed, e.g.: 96.3, 103.7")


if __name__ == "__main__":
    main()
