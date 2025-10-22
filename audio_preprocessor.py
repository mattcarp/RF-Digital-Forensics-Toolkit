#!/usr/bin/env python3
"""
RF Audio Preprocessor for Maritime SDRplay Captures
Provides both synchronous and async processing interfaces
Compatible with maritime_aviation_capture.py and existing code
"""

import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
from scipy import signal
from scipy.io import wavfile

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    # Attempt to import the new implementation for async processing
    from src.audio_processor import AudioConfig as _AudioConfig
    from src.audio_processor import RFAudioProcessor
except Exception:
    RFAudioProcessor = None  # type: ignore
    _AudioConfig = None  # type: ignore


@dataclass
class AudioPreprocessorConfig:
    sample_rate: int = 48000
    elevenlabs_api_key: Optional[str] = None


class AudioPreprocessor:
    """
    RF-specific audio preprocessor with synchronous interface
    Optimized for maritime VHF captures from SDRplay hardware
    """

    def __init__(self, config: Optional[AudioPreprocessorConfig] = None):
        self.config = config or AudioPreprocessorConfig()

        # Initialize async processor if available
        if RFAudioProcessor and _AudioConfig:
            self._rf = RFAudioProcessor(
                _AudioConfig(
                    sample_rate=self.config.sample_rate,
                    elevenlabs_api_key=self.config.elevenlabs_api_key,
                )
            )
        else:
            self._rf = None

        logger.info(
            f"AudioPreprocessor initialized with sample rate: {self.config.sample_rate}"
        )

    def preprocess_rf_audio(
        self, audio_data: np.ndarray, sample_rate: int
    ) -> np.ndarray:
        """RF-specific preprocessing for maritime VHF captures"""

        # Remove DC offset (common in direct conversion receivers)
        audio_data = audio_data - np.mean(audio_data)

        # High-pass filter to remove sub-audio frequencies and power line hum
        sos = signal.butter(4, 80, "hp", fs=sample_rate, output="sos")
        audio_data = signal.sosfilt(sos, audio_data)

        # Maritime VHF voice band filter (300Hz - 3.4kHz)
        sos_low = signal.butter(4, 3400, "lp", fs=sample_rate, output="sos")
        audio_data = signal.sosfilt(sos_low, audio_data)

        sos_high = signal.butter(4, 300, "hp", fs=sample_rate, output="sos")
        audio_data = signal.sosfilt(sos_high, audio_data)

        # Remove 50Hz European power line interference (Malta location)
        f0 = 50.0
        Q = 30.0
        b, a = signal.iirnotch(f0, Q, sample_rate)
        audio_data = signal.filtfilt(b, a, audio_data)

        # Remove harmonics of 50Hz
        for harmonic in [100, 150, 200, 250]:
            b, a = signal.iirnotch(harmonic, Q, sample_rate)
            audio_data = signal.filtfilt(b, a, audio_data)

        # Normalize amplitude
        max_val = np.max(np.abs(audio_data))
        if max_val > 0:
            audio_data = audio_data / max_val * 0.8

        return audio_data

    def apply_noise_gate(
        self, audio_data: np.ndarray, threshold_db: float = -40
    ) -> np.ndarray:
        """Apply simple noise gating for maritime RF captures"""

        # Calculate RMS energy in dB
        rms = np.sqrt(np.mean(audio_data**2))
        rms_db = 20 * np.log10(rms + 1e-10)

        # Apply gate
        if rms_db < threshold_db:
            audio_data = audio_data * 0.1  # Attenuate noise

        return audio_data

    def process_file_sync(self, input_path: Path, output_path: Path = None) -> Path:
        """
        Synchronous RF audio processing without async dependencies
        Direct processing using scipy for maritime VHF optimization
        """

        logger.info(f"Processing RF audio file (sync): {input_path}")

        # Read input audio
        try:
            sample_rate, audio_data = wavfile.read(input_path)
        except Exception as e:
            logger.error(f"Failed to read audio file {input_path}: {e}")
            return input_path

        # Ensure mono
        if len(audio_data.shape) > 1:
            audio_data = np.mean(audio_data, axis=1)

        # Convert to float
        if audio_data.dtype == np.int16:
            audio_data = audio_data.astype(np.float32) / 32768.0
        elif audio_data.dtype == np.int32:
            audio_data = audio_data.astype(np.float32) / 2147483648.0

        # Apply RF preprocessing
        audio_data = self.preprocess_rf_audio(audio_data, sample_rate)

        # Apply noise gating
        audio_data = self.apply_noise_gate(audio_data)

        # Determine output path
        if output_path is None:
            output_dir = input_path.parent / "processed"
            output_dir.mkdir(exist_ok=True)
            output_path = output_dir / f"{input_path.stem}_processed.wav"

        # Save processed audio
        try:
            wavfile.write(
                output_path, sample_rate, (audio_data * 32767).astype(np.int16)
            )
            logger.info(f"Processed audio saved to: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Failed to write processed audio to {output_path}: {e}")
            return input_path

    def process_file(self, input_path: Path, output_path: Path = None) -> Path:
        """
        Main processing interface - tries async first, falls back to sync
        Compatible with maritime_aviation_capture.py usage
        """

        # Try async processing first if available
        if self._rf is not None and self.config.elevenlabs_api_key:
            try:

                async def _run():
                    async with self._rf:
                        return await self._rf.process_file(
                            input_path, output_path.parent if output_path else None
                        )

                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)

                return loop.run_until_complete(_run())
            except Exception as e:
                logger.warning(f"Async processing failed, falling back to sync: {e}")

        # Fall back to synchronous processing
        return self.process_file_sync(input_path, output_path)

    def process_maritime_audio(self, input_path: Path) -> Path:
        """
        Process maritime VHF audio with optimized settings
        Specific method for maritime frequency processing
        """

        logger.info(f"Processing maritime VHF audio: {input_path}")

        output_dir = input_path.parent / "maritime_processed"
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / f"{input_path.stem}_maritime.wav"

        return self.process_file_sync(input_path, output_path)
