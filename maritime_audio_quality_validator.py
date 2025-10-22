#!/usr/bin/env python3
"""
Maritime Audio Quality Validator

Comprehensive audio quality validation system specifically designed for maritime RF communications
and ElevenLabs voice isolation assessment. Provides detailed quality metrics, before/after
comparison analysis, and maritime-specific validation criteria.

Author: RF Digital Forensics Toolkit
License: MIT
"""

import json
import logging
import os
import sys
import threading
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import librosa
import librosa.display
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal
from scipy.io import wavfile


@dataclass
class AudioMetrics:
    """Comprehensive audio quality metrics."""

    # Basic metrics
    duration_seconds: float
    sample_rate: int
    channels: int
    bit_depth: int
    file_size_bytes: int

    # Signal quality metrics
    rms_level: float
    peak_level: float
    dynamic_range: float
    snr_db: float
    thd_percent: float

    # Frequency analysis
    fundamental_frequency: Optional[float]
    frequency_range_hz: Tuple[float, float]
    spectral_centroid: float
    spectral_bandwidth: float
    spectral_rolloff: float

    # Voice-specific metrics
    voice_activity_ratio: float
    speech_clarity_score: float
    intelligibility_score: float

    # Maritime-specific metrics
    background_noise_level: float
    engine_noise_presence: float
    weather_interference: float
    rf_interference_level: float

    # Perceptual quality
    perceived_quality_score: float  # 0-1 scale


@dataclass
class ComparisonResult:
    """Results from comparing original and processed audio."""

    original_metrics: AudioMetrics
    processed_metrics: AudioMetrics

    # Improvement metrics
    snr_improvement_db: float
    noise_reduction_db: float
    clarity_improvement: float
    intelligibility_improvement: float

    # Overall quality assessment
    quality_improvement_score: float  # 0-1 scale
    processing_effectiveness: str  # 'excellent', 'good', 'fair', 'poor'

    # Specific improvements
    engine_noise_reduction: float
    weather_noise_reduction: float
    rf_interference_reduction: float

    # Quality validation
    passes_maritime_standards: bool
    validation_notes: List[str]


@dataclass
class ValidationReport:
    """Comprehensive validation report."""

    file_path: str
    communication_type: str
    timestamp: datetime
    comparison_result: Optional[ComparisonResult]
    isolated_file_path: Optional[str]

    # Processing metadata
    processing_cost: Optional[float]
    processing_time: Optional[float]

    # Recommendations
    recommendations: List[str]
    quality_certificate: bool  # Whether this passes for forensic use


class MaritimeAudioQualityValidator:
    """Advanced quality validation system for maritime RF communications."""

    def __init__(self, config_file: Optional[str] = None):
        self.project_root = Path(__file__).parent
        self.validation_results_dir = self.project_root / "validation_results"
        self.validation_results_dir.mkdir(parents=True, exist_ok=True)

        # Load configuration
        self.config = self.load_config(config_file)

        # Setup logging
        self.setup_logging()
        self.logger = logging.getLogger(__name__)

        # Processing state
        self.validation_cache = {}
        self.processing_lock = threading.Lock()

        # Maritime-specific frequency ranges (Hz)
        self.maritime_frequency_ranges = {
            "voice_fundamental": (80, 250),  # Human voice fundamental
            "voice_harmonics": (250, 4000),  # Voice harmonics for intelligibility
            "maritime_vhf": (156000000, 162000000),  # VHF maritime band
            "emergency": (121500000, 243000000),  # Emergency frequencies
        }

        # Quality thresholds for maritime communications
        self.quality_thresholds = {
            "minimum_snr_db": 10.0,  # Minimum SNR for clear communication
            "minimum_intelligibility": 0.70,  # 70% intelligibility minimum
            "maximum_noise_level": -40.0,  # Maximum background noise (dB)
            "minimum_voice_activity": 0.30,  # 30% minimum voice activity
            "forensic_quality_threshold": 0.80,  # 80% quality for forensic use
        }

    def load_config(self, config_file: Optional[str]) -> Dict[str, Any]:
        """Load validator configuration."""
        default_config = {
            "analysis_settings": {
                "fft_size": 2048,
                "hop_length": 512,
                "window_type": "hann",
                "frequency_resolution": 10.0,  # Hz
                "time_resolution": 0.01,  # seconds
            },
            "maritime_standards": {
                "minimum_snr": 12.0,  # dB
                "minimum_intelligibility": 0.75,
                "maximum_distortion": 5.0,  # % THD
                "voice_band_range": [300, 3400],  # Hz
                "emergency_priority_boost": 1.5,
            },
            "noise_analysis": {
                "engine_frequency_range": [20, 200],  # Hz - typical engine noise
                "weather_frequency_range": [0, 1000],  # Hz - wind/rain noise
                "power_line_frequencies": [
                    50,
                    60,
                    100,
                    120,
                ],  # Hz - power line interference
                "rf_interference_threshold": -50.0,  # dB
            },
            "validation_criteria": {
                "excellent_threshold": 0.85,
                "good_threshold": 0.70,
                "fair_threshold": 0.50,
                "poor_threshold": 0.30,
            },
        }

        if config_file and Path(config_file).exists():
            try:
                with open(config_file, "r") as f:
                    user_config = json.load(f)
                self._deep_merge_dict(default_config, user_config)
            except Exception as e:
                print(f"Warning: Could not load config file {config_file}: {e}")

        return default_config

    def _deep_merge_dict(self, base: Dict, update: Dict) -> None:
        """Recursively merge dictionaries."""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge_dict(base[key], value)
            else:
                base[key] = value

    def setup_logging(self):
        """Setup logging for quality validation."""
        log_file = (
            self.validation_results_dir
            / f"quality_validation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        )

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)],
        )

    def load_audio_file(self, file_path: str) -> Tuple[np.ndarray, int]:
        """Load audio file and return audio data and sample rate."""
        try:
            # Try librosa first (handles multiple formats)
            audio_data, sample_rate = librosa.load(file_path, sr=None, mono=True)
            return audio_data, sample_rate
        except Exception as e:
            self.logger.warning(f"Librosa failed for {file_path}, trying scipy: {e}")

            try:
                # Fallback to scipy for WAV files
                sample_rate, audio_data = wavfile.read(file_path)

                # Convert to float and normalize
                if audio_data.dtype == np.int16:
                    audio_data = audio_data.astype(np.float32) / 32768.0
                elif audio_data.dtype == np.int32:
                    audio_data = audio_data.astype(np.float32) / 2147483648.0

                # Convert to mono if stereo
                if len(audio_data.shape) > 1:
                    audio_data = np.mean(audio_data, axis=1)

                return audio_data, sample_rate
            except Exception as e:
                raise Exception(f"Could not load audio file {file_path}: {e}")

    def analyze_audio_quality(
        self, file_path: str, communication_type: str = "unknown"
    ) -> AudioMetrics:
        """Perform comprehensive audio quality analysis."""
        self.logger.info(f"Analyzing audio quality: {os.path.basename(file_path)}")

        # Load audio data
        audio_data, sample_rate = self.load_audio_file(file_path)
        duration = len(audio_data) / sample_rate

        # Basic file metrics
        file_stats = Path(file_path).stat()

        # Calculate basic audio metrics
        rms_level = np.sqrt(np.mean(audio_data**2))
        peak_level = np.max(np.abs(audio_data))
        dynamic_range = 20 * np.log10(peak_level / max(rms_level, 1e-10))

        # Signal-to-noise ratio estimation
        snr_db = self._estimate_snr(audio_data, sample_rate)

        # Total Harmonic Distortion
        thd_percent = self._calculate_thd(audio_data, sample_rate)

        # Frequency analysis using librosa
        spectral_centroids = librosa.feature.spectral_centroid(
            y=audio_data, sr=sample_rate
        )[0]
        spectral_bandwidth = librosa.feature.spectral_bandwidth(
            y=audio_data, sr=sample_rate
        )[0]
        spectral_rolloff = librosa.feature.spectral_rolloff(
            y=audio_data, sr=sample_rate
        )[0]

        # Voice activity detection
        voice_activity_ratio = self._detect_voice_activity(audio_data, sample_rate)

        # Speech quality metrics
        speech_clarity_score = self._calculate_speech_clarity(audio_data, sample_rate)
        intelligibility_score = self._calculate_intelligibility(audio_data, sample_rate)

        # Maritime-specific noise analysis
        background_noise_level = self._analyze_background_noise(audio_data, sample_rate)
        engine_noise_presence = self._detect_engine_noise(audio_data, sample_rate)
        weather_interference = self._detect_weather_interference(
            audio_data, sample_rate
        )
        rf_interference_level = self._detect_rf_interference(audio_data, sample_rate)

        # Fundamental frequency detection
        fundamental_freq = self._detect_fundamental_frequency(audio_data, sample_rate)

        # Frequency range analysis
        freqs, psd = signal.welch(audio_data, sample_rate, nperseg=1024)
        significant_power_threshold = np.max(psd) * 0.01  # 1% of peak power
        freq_range = self._get_frequency_range(freqs, psd, significant_power_threshold)

        # Overall perceived quality score
        perceived_quality_score = self._calculate_perceived_quality(
            snr_db,
            speech_clarity_score,
            intelligibility_score,
            voice_activity_ratio,
            communication_type,
        )

        # Get bit depth from file if possible
        bit_depth = 16  # Default assumption
        try:
            with wave.open(file_path, "rb") as wav_file:
                bit_depth = wav_file.getsampwidth() * 8
        except:
            pass

        return AudioMetrics(
            duration_seconds=duration,
            sample_rate=sample_rate,
            channels=1,  # We convert to mono
            bit_depth=bit_depth,
            file_size_bytes=file_stats.st_size,
            rms_level=float(rms_level),
            peak_level=float(peak_level),
            dynamic_range=float(dynamic_range),
            snr_db=float(snr_db),
            thd_percent=float(thd_percent),
            fundamental_frequency=fundamental_freq,
            frequency_range_hz=freq_range,
            spectral_centroid=float(np.mean(spectral_centroids)),
            spectral_bandwidth=float(np.mean(spectral_bandwidth)),
            spectral_rolloff=float(np.mean(spectral_rolloff)),
            voice_activity_ratio=float(voice_activity_ratio),
            speech_clarity_score=float(speech_clarity_score),
            intelligibility_score=float(intelligibility_score),
            background_noise_level=float(background_noise_level),
            engine_noise_presence=float(engine_noise_presence),
            weather_interference=float(weather_interference),
            rf_interference_level=float(rf_interference_level),
            perceived_quality_score=float(perceived_quality_score),
        )

    def _estimate_snr(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Estimate signal-to-noise ratio."""
        # Use voice activity detection to separate signal from noise
        # Simple energy-based approach
        frame_length = int(sample_rate * 0.025)  # 25ms frames
        hop_length = int(sample_rate * 0.010)  # 10ms hop

        # Calculate frame energies
        frames = librosa.util.frame(
            audio_data, frame_length=frame_length, hop_length=hop_length, axis=0
        )
        frame_energies = np.sum(frames**2, axis=0)

        # Threshold-based voice activity detection
        energy_threshold = np.percentile(
            frame_energies, 30
        )  # 30th percentile as noise floor

        voice_frames = frame_energies > energy_threshold * 3  # Voice = 3x noise floor
        noise_frames = frame_energies <= energy_threshold

        if np.sum(voice_frames) > 0 and np.sum(noise_frames) > 0:
            signal_power = np.mean(frame_energies[voice_frames])
            noise_power = np.mean(frame_energies[noise_frames])

            snr_linear = signal_power / max(noise_power, 1e-10)
            return 10 * np.log10(max(snr_linear, 1e-10))
        else:
            # Fallback: use dynamic range as rough SNR estimate
            return 20 * np.log10(
                np.max(np.abs(audio_data)) / max(np.std(audio_data), 1e-10)
            )

    def _calculate_thd(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Calculate Total Harmonic Distortion."""
        # Get frequency domain representation
        fft = np.fft.rfft(audio_data)
        freqs = np.fft.rfftfreq(len(audio_data), 1 / sample_rate)
        magnitude = np.abs(fft)

        # Find fundamental frequency
        # Look in voice range (80-400 Hz)
        voice_range = (freqs >= 80) & (freqs <= 400)
        if np.sum(voice_range) > 0:
            fundamental_idx = np.argmax(magnitude[voice_range])
            fundamental_freq = freqs[voice_range][fundamental_idx]
            fundamental_power = magnitude[voice_range][fundamental_idx] ** 2

            # Find harmonics (2f, 3f, 4f, 5f)
            harmonic_power = 0
            for harmonic in [2, 3, 4, 5]:
                harmonic_freq = fundamental_freq * harmonic
                # Find closest frequency bin
                harmonic_idx = np.argmin(np.abs(freqs - harmonic_freq))
                if harmonic_idx < len(magnitude):
                    harmonic_power += magnitude[harmonic_idx] ** 2

            # THD = sqrt(sum of harmonic powers) / fundamental power
            if fundamental_power > 0:
                thd = np.sqrt(harmonic_power) / np.sqrt(fundamental_power)
                return min(100.0, thd * 100)  # Cap at 100%

        return 0.0  # No clear fundamental found

    def _detect_voice_activity(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Detect voice activity ratio in the audio."""
        # Use spectral features to detect voice activity
        frame_length = int(sample_rate * 0.025)  # 25ms
        hop_length = int(sample_rate * 0.010)  # 10ms

        # Extract spectral features
        spectral_centroids = librosa.feature.spectral_centroid(
            y=audio_data, sr=sample_rate, hop_length=hop_length, n_fft=frame_length * 2
        )[0]

        zero_crossing_rates = librosa.feature.zero_crossing_rate(
            audio_data, frame_length=frame_length, hop_length=hop_length
        )[0]

        rms_energy = librosa.feature.rms(
            y=audio_data, frame_length=frame_length, hop_length=hop_length
        )[0]

        # Voice activity detection based on multiple features
        # Voice typically has:
        # - Higher spectral centroid (500-2000 Hz)
        # - Moderate zero crossing rate
        # - Sufficient energy

        voice_indicators = (
            (spectral_centroids > 500)
            & (spectral_centroids < 2500)  # Voice frequency range
            & (zero_crossing_rates > 0.01)
            & (zero_crossing_rates < 0.15)  # Moderate ZCR
            & (rms_energy > np.percentile(rms_energy, 20))  # Above noise floor
        )

        return np.sum(voice_indicators) / len(voice_indicators)

    def _calculate_speech_clarity(
        self, audio_data: np.ndarray, sample_rate: int
    ) -> float:
        """Calculate speech clarity score based on spectral characteristics."""
        # Get power spectral density
        freqs, psd = signal.welch(audio_data, sample_rate, nperseg=1024)

        # Define important frequency bands for speech clarity
        bands = {
            "fundamental": (80, 250),  # Voice fundamental
            "formants": (250, 2500),  # Formant frequencies
            "consonants": (2500, 8000),  # Consonant clarity
            "noise": (0, 80),  # Low frequency noise
        }

        band_powers = {}
        for band_name, (low, high) in bands.items():
            band_mask = (freqs >= low) & (freqs <= high)
            band_powers[band_name] = np.sum(psd[band_mask])

        # Clarity metric: ratio of speech bands to noise
        speech_power = (
            band_powers["fundamental"]
            + band_powers["formants"]
            + band_powers["consonants"]
        )
        noise_power = band_powers["noise"]

        if noise_power > 0:
            clarity_ratio = speech_power / noise_power
            # Convert to 0-1 scale
            clarity_score = np.tanh(clarity_ratio / 10.0)  # Normalize
        else:
            clarity_score = 0.8  # High score if no low-frequency noise

        return min(1.0, max(0.0, clarity_score))

    def _calculate_intelligibility(
        self, audio_data: np.ndarray, sample_rate: int
    ) -> float:
        """Calculate intelligibility score based on articulation index principles."""
        # Get power spectral density
        freqs, psd = signal.welch(audio_data, sample_rate, nperseg=2048)

        # Critical bands for speech intelligibility (simplified articulation index)
        critical_bands = [
            (250, 350, 0.05),  # Weight, importance
            (350, 450, 0.08),
            (450, 570, 0.10),
            (570, 700, 0.11),
            (700, 840, 0.12),
            (840, 1000, 0.14),
            (1000, 1170, 0.15),
            (1170, 1370, 0.16),
            (1370, 1600, 0.15),
            (1600, 1850, 0.10),
            (1850, 2150, 0.08),
            (2150, 2500, 0.07),
            (2500, 2900, 0.06),
            (2900, 3400, 0.05),
        ]

        intelligibility_score = 0.0
        total_weight = 0.0

        for low_freq, high_freq, weight in critical_bands:
            band_mask = (freqs >= low_freq) & (freqs <= high_freq)
            if np.sum(band_mask) > 0:
                band_power = np.sum(psd[band_mask])

                # Convert to dB and apply articulation index formula
                if band_power > 0:
                    band_db = 10 * np.log10(band_power)
                    # Simplified articulation contribution
                    # Assume good intelligibility between -20 and +20 dB relative to mean
                    mean_db = 10 * np.log10(np.mean(psd))
                    relative_db = band_db - mean_db

                    # Contribution function (0 to 1)
                    if relative_db < -30:
                        contribution = 0.0
                    elif relative_db > 15:
                        contribution = 1.0
                    else:
                        contribution = (relative_db + 30) / 45

                    intelligibility_score += weight * contribution
                    total_weight += weight

        if total_weight > 0:
            intelligibility_score /= total_weight

        return min(1.0, max(0.0, intelligibility_score))

    def _analyze_background_noise(
        self, audio_data: np.ndarray, sample_rate: int
    ) -> float:
        """Analyze background noise level."""
        # Use quieter sections to estimate background noise
        frame_length = int(sample_rate * 0.100)  # 100ms frames
        hop_length = int(sample_rate * 0.050)  # 50ms hop

        frames = librosa.util.frame(
            audio_data, frame_length=frame_length, hop_length=hop_length, axis=0
        )
        frame_rms = np.sqrt(np.mean(frames**2, axis=0))

        # Background noise is estimated from quieter frames
        noise_threshold = np.percentile(frame_rms, 25)  # 25th percentile
        noise_frames = frame_rms <= noise_threshold

        if np.sum(noise_frames) > 0:
            background_noise = np.mean(frame_rms[noise_frames])
            # Convert to dB
            return 20 * np.log10(max(background_noise, 1e-10))
        else:
            return -60.0  # Default low noise level

    def _detect_engine_noise(self, audio_data: np.ndarray, sample_rate: int) -> float:
        """Detect presence of engine noise (typical maritime noise)."""
        # Engine noise typically appears in low frequencies (20-200 Hz)
        freqs, psd = signal.welch(audio_data, sample_rate, nperseg=4096)

        engine_band = (freqs >= 20) & (freqs <= 200)
        total_band = (freqs >= 0) & (freqs <= sample_rate / 2)

        if np.sum(engine_band) > 0 and np.sum(total_band) > 0:
            engine_power = np.sum(psd[engine_band])
            total_power = np.sum(psd[total_band])

            engine_ratio = engine_power / total_power
            return min(1.0, engine_ratio * 5.0)  # Scale to 0-1 range

        return 0.0

    def _detect_weather_interference(
        self, audio_data: np.ndarray, sample_rate: int
    ) -> float:
        """Detect weather-related interference (wind, rain)."""
        # Weather noise is typically broadband with emphasis on low-mid frequencies
        freqs, psd = signal.welch(audio_data, sample_rate, nperseg=2048)

        # Weather interference characteristics
        weather_band = (freqs >= 0) & (freqs <= 1000)  # 0-1kHz
        speech_band = (freqs >= 300) & (freqs <= 3400)  # Speech band

        if np.sum(weather_band) > 0 and np.sum(speech_band) > 0:
            weather_power = np.sum(psd[weather_band])
            speech_power = np.sum(psd[speech_band])

            # High weather interference if low frequencies dominate
            if speech_power > 0:
                interference_ratio = weather_power / speech_power
                return min(1.0, interference_ratio / 3.0)

        return 0.0

    def _detect_rf_interference(
        self, audio_data: np.ndarray, sample_rate: int
    ) -> float:
        """Detect RF interference patterns."""
        # RF interference often appears as periodic signals or harmonics
        # Look for strong periodic components that aren't in voice range

        # Calculate autocorrelation to find periodic components
        autocorr = np.correlate(audio_data, audio_data, mode="full")
        autocorr = autocorr[autocorr.size // 2 :]

        # Look for strong periodic components
        # RF interference often has regular patterns
        max_lag = min(len(autocorr) // 4, sample_rate // 10)  # Up to 100ms lag
        periodic_strength = (
            np.max(autocorr[sample_rate // 1000 : max_lag]) / autocorr[0]
        )

        # Also check for narrow-band interference in frequency domain
        freqs, psd = signal.welch(audio_data, sample_rate, nperseg=4096)

        # Look for narrow peaks that might indicate RF interference
        # Calculate local maxima ratio
        peak_indices = signal.find_peaks(psd, height=np.max(psd) * 0.1)[0]
        if len(peak_indices) > 0:
            peak_power = np.sum(psd[peak_indices])
            total_power = np.sum(psd)
            narrowband_ratio = peak_power / total_power
        else:
            narrowband_ratio = 0.0

        # Combine periodic and narrowband indicators
        interference_score = max(periodic_strength * 0.5, narrowband_ratio * 2.0)
        return min(1.0, max(0.0, interference_score))

    def _detect_fundamental_frequency(
        self, audio_data: np.ndarray, sample_rate: int
    ) -> Optional[float]:
        """Detect fundamental frequency of voice."""
        # Use autocorrelation method for pitch detection
        # Focus on voice range (80-400 Hz)
        min_period = int(sample_rate / 400)  # 400 Hz max
        max_period = int(sample_rate / 80)  # 80 Hz min

        # Autocorrelation
        autocorr = np.correlate(audio_data, audio_data, mode="full")
        autocorr = autocorr[autocorr.size // 2 :]

        # Find peak in the voice range
        search_range = autocorr[min_period : min(max_period, len(autocorr))]

        if len(search_range) > 0:
            peak_idx = np.argmax(search_range) + min_period
            fundamental_freq = sample_rate / peak_idx

            # Validate that this is a reasonable fundamental frequency
            if 80 <= fundamental_freq <= 400:
                return fundamental_freq

        return None

    def _get_frequency_range(
        self, freqs: np.ndarray, psd: np.ndarray, threshold: float
    ) -> Tuple[float, float]:
        """Get the frequency range containing significant power."""
        significant_bins = psd >= threshold

        if np.sum(significant_bins) > 0:
            significant_freqs = freqs[significant_bins]
            return (float(np.min(significant_freqs)), float(np.max(significant_freqs)))
        else:
            return (0.0, float(freqs[-1]))

    def _calculate_perceived_quality(
        self,
        snr_db: float,
        clarity: float,
        intelligibility: float,
        voice_activity: float,
        communication_type: str,
    ) -> float:
        """Calculate overall perceived quality score."""
        # Weight factors based on communication type
        weights = {
            "coast_guard": {
                "snr": 0.4,
                "clarity": 0.2,
                "intelligibility": 0.3,
                "activity": 0.1,
            },
            "emergency": {
                "snr": 0.4,
                "clarity": 0.2,
                "intelligibility": 0.3,
                "activity": 0.1,
            },
            "bridge_to_bridge": {
                "snr": 0.3,
                "clarity": 0.3,
                "intelligibility": 0.3,
                "activity": 0.1,
            },
            "port_ops": {
                "snr": 0.3,
                "clarity": 0.3,
                "intelligibility": 0.2,
                "activity": 0.2,
            },
            "marina": {
                "snr": 0.25,
                "clarity": 0.25,
                "intelligibility": 0.25,
                "activity": 0.25,
            },
            "aviation_atc": {
                "snr": 0.35,
                "clarity": 0.25,
                "intelligibility": 0.3,
                "activity": 0.1,
            },
            "unknown": {
                "snr": 0.3,
                "clarity": 0.3,
                "intelligibility": 0.3,
                "activity": 0.1,
            },
        }

        weight = weights.get(communication_type, weights["unknown"])

        # Normalize SNR to 0-1 scale (0-30 dB range)
        snr_normalized = np.clip(snr_db / 30.0, 0.0, 1.0)

        # Calculate weighted score
        quality_score = (
            weight["snr"] * snr_normalized
            + weight["clarity"] * clarity
            + weight["intelligibility"] * intelligibility
            + weight["activity"] * voice_activity
        )

        return np.clip(quality_score, 0.0, 1.0)

    def compare_audio_files(
        self,
        original_path: str,
        processed_path: str,
        communication_type: str = "unknown",
    ) -> ComparisonResult:
        """Compare original and processed audio files."""
        self.logger.info(
            f"Comparing audio files: {os.path.basename(original_path)} vs {os.path.basename(processed_path)}"
        )

        # Analyze both files
        original_metrics = self.analyze_audio_quality(original_path, communication_type)
        processed_metrics = self.analyze_audio_quality(
            processed_path, communication_type
        )

        # Calculate improvements
        snr_improvement = processed_metrics.snr_db - original_metrics.snr_db
        noise_reduction = (
            original_metrics.background_noise_level
            - processed_metrics.background_noise_level
        )
        clarity_improvement = (
            processed_metrics.speech_clarity_score
            - original_metrics.speech_clarity_score
        )
        intelligibility_improvement = (
            processed_metrics.intelligibility_score
            - original_metrics.intelligibility_score
        )

        # Maritime-specific improvements
        engine_noise_reduction = (
            original_metrics.engine_noise_presence
            - processed_metrics.engine_noise_presence
        )
        weather_noise_reduction = (
            original_metrics.weather_interference
            - processed_metrics.weather_interference
        )
        rf_interference_reduction = (
            original_metrics.rf_interference_level
            - processed_metrics.rf_interference_level
        )

        # Overall quality improvement score
        quality_improvement_score = (
            processed_metrics.perceived_quality_score
            - original_metrics.perceived_quality_score
        )

        # Determine processing effectiveness
        if quality_improvement_score >= 0.3:
            effectiveness = "excellent"
        elif quality_improvement_score >= 0.2:
            effectiveness = "good"
        elif quality_improvement_score >= 0.1:
            effectiveness = "fair"
        else:
            effectiveness = "poor"

        # Check maritime standards compliance
        passes_standards = self._check_maritime_standards(
            processed_metrics, communication_type
        )

        # Generate validation notes
        validation_notes = self._generate_validation_notes(
            original_metrics, processed_metrics, quality_improvement_score
        )

        return ComparisonResult(
            original_metrics=original_metrics,
            processed_metrics=processed_metrics,
            snr_improvement_db=snr_improvement,
            noise_reduction_db=noise_reduction,
            clarity_improvement=clarity_improvement,
            intelligibility_improvement=intelligibility_improvement,
            quality_improvement_score=quality_improvement_score,
            processing_effectiveness=effectiveness,
            engine_noise_reduction=engine_noise_reduction,
            weather_noise_reduction=weather_noise_reduction,
            rf_interference_reduction=rf_interference_reduction,
            passes_maritime_standards=passes_standards,
            validation_notes=validation_notes,
        )

    def _check_maritime_standards(
        self, metrics: AudioMetrics, communication_type: str
    ) -> bool:
        """Check if audio meets maritime communication standards."""
        standards = self.config["maritime_standards"]

        # Check basic requirements
        requirements = [
            metrics.snr_db >= standards["minimum_snr"],
            metrics.intelligibility_score >= standards["minimum_intelligibility"],
            metrics.thd_percent <= standards["maximum_distortion"],
        ]

        # Voice band energy requirement
        voice_band_low, voice_band_high = standards["voice_band_range"]
        freq_low, freq_high = metrics.frequency_range_hz

        # Check if significant energy is in voice band
        voice_band_coverage = max(voice_band_low, freq_low) <= min(
            voice_band_high, freq_high
        )
        requirements.append(voice_band_coverage)

        # Emergency communications get relaxed standards
        if communication_type in ["coast_guard", "emergency"]:
            # Lower thresholds for emergency
            requirements = [
                metrics.snr_db >= standards["minimum_snr"] * 0.8,
                metrics.intelligibility_score
                >= standards["minimum_intelligibility"] * 0.8,
                metrics.thd_percent <= standards["maximum_distortion"] * 1.2,
                voice_band_coverage,
            ]

        return all(requirements)

    def _generate_validation_notes(
        self, original: AudioMetrics, processed: AudioMetrics, improvement_score: float
    ) -> List[str]:
        """Generate validation notes for the comparison."""
        notes = []

        # SNR improvements
        snr_diff = processed.snr_db - original.snr_db
        if snr_diff > 5:
            notes.append(f"Excellent SNR improvement: +{snr_diff:.1f} dB")
        elif snr_diff > 2:
            notes.append(f"Good SNR improvement: +{snr_diff:.1f} dB")
        elif snr_diff > 0:
            notes.append(f"Moderate SNR improvement: +{snr_diff:.1f} dB")
        else:
            notes.append(f"SNR degradation: {snr_diff:.1f} dB")

        # Intelligibility improvements
        intel_diff = processed.intelligibility_score - original.intelligibility_score
        if intel_diff > 0.2:
            notes.append(f"Significant intelligibility improvement: +{intel_diff:.2f}")
        elif intel_diff > 0.1:
            notes.append(f"Good intelligibility improvement: +{intel_diff:.2f}")
        elif intel_diff > 0:
            notes.append(f"Slight intelligibility improvement: +{intel_diff:.2f}")
        else:
            notes.append(f"Intelligibility unchanged or decreased: {intel_diff:.2f}")

        # Noise reductions
        engine_reduction = (
            original.engine_noise_presence - processed.engine_noise_presence
        )
        if engine_reduction > 0.3:
            notes.append(f"Excellent engine noise reduction: -{engine_reduction:.2f}")
        elif engine_reduction > 0.1:
            notes.append(f"Good engine noise reduction: -{engine_reduction:.2f}")

        weather_reduction = (
            original.weather_interference - processed.weather_interference
        )
        if weather_reduction > 0.2:
            notes.append(
                f"Significant weather interference reduction: -{weather_reduction:.2f}"
            )

        rf_reduction = original.rf_interference_level - processed.rf_interference_level
        if rf_reduction > 0.2:
            notes.append(f"RF interference reduction: -{rf_reduction:.2f}")

        # Overall assessment
        if improvement_score > 0.3:
            notes.append("EXCELLENT: Substantial quality improvement achieved")
        elif improvement_score > 0.2:
            notes.append("GOOD: Significant quality improvement achieved")
        elif improvement_score > 0.1:
            notes.append("FAIR: Moderate quality improvement achieved")
        elif improvement_score > 0:
            notes.append("POOR: Minimal quality improvement achieved")
        else:
            notes.append("WARNING: Processing may have degraded audio quality")

        return notes

    def generate_quality_visualization(
        self, comparison_result: ComparisonResult, output_path: str
    ):
        """Generate visual comparison of audio quality metrics."""
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle(
            "Maritime Audio Quality Comparison", fontsize=16, fontweight="bold"
        )

        original = comparison_result.original_metrics
        processed = comparison_result.processed_metrics

        # SNR Comparison
        ax1 = axes[0, 0]
        categories = ["Original", "Processed"]
        snr_values = [original.snr_db, processed.snr_db]
        colors = ["lightcoral", "lightgreen"]

        bars1 = ax1.bar(categories, snr_values, color=colors)
        ax1.set_title("Signal-to-Noise Ratio (dB)", fontweight="bold")
        ax1.set_ylabel("SNR (dB)")
        ax1.grid(True, alpha=0.3)

        # Add value labels on bars
        for bar, value in zip(bars1, snr_values):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.5,
                f"{value:.1f}",
                ha="center",
                va="bottom",
                fontweight="bold",
            )

        # Quality Metrics Radar Chart (simplified as bar chart)
        ax2 = axes[0, 1]
        metrics = ["Clarity", "Intelligibility", "Voice Activity"]
        original_values = [
            original.speech_clarity_score,
            original.intelligibility_score,
            original.voice_activity_ratio,
        ]
        processed_values = [
            processed.speech_clarity_score,
            processed.intelligibility_score,
            processed.voice_activity_ratio,
        ]

        x = np.arange(len(metrics))
        width = 0.35

        bars2 = ax2.bar(
            x - width / 2,
            original_values,
            width,
            label="Original",
            color="lightcoral",
            alpha=0.7,
        )
        bars3 = ax2.bar(
            x + width / 2,
            processed_values,
            width,
            label="Processed",
            color="lightgreen",
            alpha=0.7,
        )

        ax2.set_title("Quality Metrics Comparison", fontweight="bold")
        ax2.set_ylabel("Score (0-1)")
        ax2.set_xticks(x)
        ax2.set_xticklabels(metrics)
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        # Noise Analysis
        ax3 = axes[1, 0]
        noise_types = [
            "Background\nNoise",
            "Engine\nNoise",
            "Weather\nInterference",
            "RF\nInterference",
        ]
        original_noise = [
            original.background_noise_level,
            original.engine_noise_presence,
            original.weather_interference,
            original.rf_interference_level,
        ]
        processed_noise = [
            processed.background_noise_level,
            processed.engine_noise_presence,
            processed.weather_interference,
            processed.rf_interference_level,
        ]

        x = np.arange(len(noise_types))
        bars4 = ax3.bar(
            x - width / 2,
            original_noise,
            width,
            label="Original",
            color="lightcoral",
            alpha=0.7,
        )
        bars5 = ax3.bar(
            x + width / 2,
            processed_noise,
            width,
            label="Processed",
            color="lightgreen",
            alpha=0.7,
        )

        ax3.set_title("Noise Analysis", fontweight="bold")
        ax3.set_ylabel("Level")
        ax3.set_xticks(x)
        ax3.set_xticklabels(noise_types, rotation=0, ha="center")
        ax3.legend()
        ax3.grid(True, alpha=0.3)

        # Overall Quality Score
        ax4 = axes[1, 1]
        overall_categories = ["Original Quality", "Processed Quality", "Improvement"]
        overall_values = [
            original.perceived_quality_score,
            processed.perceived_quality_score,
            comparison_result.quality_improvement_score,
        ]
        overall_colors = ["lightcoral", "lightgreen", "gold"]

        bars6 = ax4.bar(overall_categories, overall_values, color=overall_colors)
        ax4.set_title("Overall Quality Assessment", fontweight="bold")
        ax4.set_ylabel("Quality Score")
        ax4.set_ylim(-0.1, 1.1)
        ax4.grid(True, alpha=0.3)

        # Add improvement indicator
        improvement_text = f"Processing Effectiveness: {comparison_result.processing_effectiveness.upper()}"
        ax4.text(
            0.5,
            0.95,
            improvement_text,
            transform=ax4.transAxes,
            ha="center",
            bbox=dict(boxstyle="round", facecolor="yellow", alpha=0.7),
            fontweight="bold",
        )

        # Add value labels
        for bar, value in zip(bars6, overall_values):
            ax4.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.02,
                f"{value:.3f}",
                ha="center",
                va="bottom",
                fontweight="bold",
            )

        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close()

        self.logger.info(f"Quality visualization saved to: {output_path}")

    def validate_batch_files(
        self,
        batch_file_paths: List[str],
        processing_results: Optional[Dict[str, str]] = None,
    ) -> List[ValidationReport]:
        """Validate a batch of maritime audio files."""
        self.logger.info(
            f"Validating batch of {len(batch_file_paths)} maritime audio files"
        )

        validation_reports = []

        # Use threading for parallel processing
        max_workers = min(4, len(batch_file_paths))

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_file = {
                executor.submit(
                    self._validate_single_file, file_path, processing_results
                ): file_path
                for file_path in batch_file_paths
            }

            for future in as_completed(future_to_file):
                file_path = future_to_file[future]

                try:
                    report = future.result()
                    validation_reports.append(report)

                    self.logger.info(
                        f"Validated: {os.path.basename(file_path)} - "
                        f"Quality: {report.comparison_result.processing_effectiveness if report.comparison_result else 'N/A'}"
                    )

                except Exception as e:
                    self.logger.error(f"Error validating {file_path}: {e}")

        return validation_reports

    def _validate_single_file(
        self, file_path: str, processing_results: Optional[Dict[str, str]] = None
    ) -> ValidationReport:
        """Validate a single maritime audio file."""
        communication_type = self._infer_communication_type(file_path)

        # Check if we have a processed version
        processed_file_path = None
        comparison_result = None

        if processing_results and file_path in processing_results:
            processed_file_path = processing_results[file_path]

        if processed_file_path and Path(processed_file_path).exists():
            # Perform comparison validation
            comparison_result = self.compare_audio_files(
                file_path, processed_file_path, communication_type
            )
        else:
            # Just analyze the original file
            original_metrics = self.analyze_audio_quality(file_path, communication_type)
            # Create a basic comparison result
            comparison_result = ComparisonResult(
                original_metrics=original_metrics,
                processed_metrics=original_metrics,  # Same as original
                snr_improvement_db=0.0,
                noise_reduction_db=0.0,
                clarity_improvement=0.0,
                intelligibility_improvement=0.0,
                quality_improvement_score=0.0,
                processing_effectiveness="not_processed",
                engine_noise_reduction=0.0,
                weather_noise_reduction=0.0,
                rf_interference_reduction=0.0,
                passes_maritime_standards=self._check_maritime_standards(
                    original_metrics, communication_type
                ),
                validation_notes=[
                    "Original file analysis only - no processing applied"
                ],
            )

        # Generate recommendations
        recommendations = self._generate_recommendations(
            comparison_result, communication_type
        )

        # Determine if this passes for forensic quality
        quality_certificate = (
            comparison_result.processed_metrics.perceived_quality_score
            >= self.quality_thresholds["forensic_quality_threshold"]
            and comparison_result.passes_maritime_standards
        )

        return ValidationReport(
            file_path=file_path,
            communication_type=communication_type,
            timestamp=datetime.now(),
            comparison_result=comparison_result,
            isolated_file_path=processed_file_path,
            processing_cost=None,  # Would be filled in by calling code
            processing_time=None,
            recommendations=recommendations,
            quality_certificate=quality_certificate,
        )

    def _infer_communication_type(self, file_path: str) -> str:
        """Infer communication type from file path."""
        file_path_lower = file_path.lower()

        if any(
            term in file_path_lower
            for term in ["coast", "guard", "rescue", "emergency", "mayday"]
        ):
            return "coast_guard"
        elif any(
            term in file_path_lower
            for term in ["bridge", "navigation", "vessel", "ship"]
        ):
            return "bridge_to_bridge"
        elif any(
            term in file_path_lower for term in ["port", "harbor", "dock", "terminal"]
        ):
            return "port_ops"
        elif any(term in file_path_lower for term in ["marina", "yacht"]):
            return "marina"
        elif any(term in file_path_lower for term in ["aviation", "atc", "tower"]):
            return "aviation_atc"
        else:
            return "unknown"

    def _generate_recommendations(
        self, comparison_result: ComparisonResult, communication_type: str
    ) -> List[str]:
        """Generate quality improvement recommendations."""
        recommendations = []
        processed = comparison_result.processed_metrics

        # SNR recommendations
        if processed.snr_db < self.quality_thresholds["minimum_snr_db"]:
            recommendations.append(
                f"SNR too low ({processed.snr_db:.1f} dB) - consider noise reduction preprocessing"
            )

        # Intelligibility recommendations
        if (
            processed.intelligibility_score
            < self.quality_thresholds["minimum_intelligibility"]
        ):
            recommendations.append(
                f"Low intelligibility ({processed.intelligibility_score:.2f}) - may need spectral enhancement"
            )

        # Background noise recommendations
        if (
            processed.background_noise_level
            > self.quality_thresholds["maximum_noise_level"]
        ):
            recommendations.append(
                "High background noise - additional noise suppression recommended"
            )

        # Voice activity recommendations
        if (
            processed.voice_activity_ratio
            < self.quality_thresholds["minimum_voice_activity"]
        ):
            recommendations.append(
                "Low voice activity detected - verify this is a voice communication"
            )

        # Maritime-specific recommendations
        if processed.engine_noise_presence > 0.5:
            recommendations.append(
                "Significant engine noise detected - consider low-frequency filtering"
            )

        if processed.weather_interference > 0.4:
            recommendations.append(
                "Weather interference detected - may benefit from adaptive filtering"
            )

        if processed.rf_interference_level > 0.3:
            recommendations.append(
                "RF interference detected - check for periodic noise patterns"
            )

        # Processing effectiveness recommendations
        if comparison_result.processing_effectiveness == "poor":
            recommendations.append(
                "Voice isolation showed minimal improvement - consider alternative processing"
            )
        elif comparison_result.processing_effectiveness == "fair":
            recommendations.append(
                "Moderate improvement achieved - may benefit from additional post-processing"
            )

        # Communication-type specific recommendations
        if (
            communication_type == "coast_guard"
            and processed.perceived_quality_score < 0.8
        ):
            recommendations.append(
                "Emergency communication quality below optimal - priority for enhancement"
            )

        if not recommendations:
            recommendations.append(
                "Audio quality meets maritime communication standards"
            )

        return recommendations

    def generate_comprehensive_report(
        self, validation_reports: List[ValidationReport], output_dir: str
    ) -> str:
        """Generate comprehensive validation report for all processed files."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        report_file = (
            output_path
            / f"maritime_quality_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

        # Compile statistics
        total_files = len(validation_reports)
        processed_files = len([r for r in validation_reports if r.isolated_file_path])

        if processed_files > 0:
            avg_improvement = np.mean(
                [
                    r.comparison_result.quality_improvement_score
                    for r in validation_reports
                    if r.comparison_result and r.isolated_file_path
                ]
            )
        else:
            avg_improvement = 0.0

        # Communication type breakdown
        comm_type_stats = {}
        for report in validation_reports:
            comm_type = report.communication_type
            if comm_type not in comm_type_stats:
                comm_type_stats[comm_type] = {
                    "count": 0,
                    "processed": 0,
                    "avg_improvement": 0.0,
                    "quality_certified": 0,
                }

            stats = comm_type_stats[comm_type]
            stats["count"] += 1

            if report.isolated_file_path:
                stats["processed"] += 1
                if report.comparison_result:
                    current_avg = stats["avg_improvement"]
                    improvement = report.comparison_result.quality_improvement_score
                    stats["avg_improvement"] = (
                        current_avg * (stats["processed"] - 1) + improvement
                    ) / stats["processed"]

            if report.quality_certificate:
                stats["quality_certified"] += 1

        # Generate comprehensive report
        comprehensive_report = {
            "report_metadata": {
                "generated_at": datetime.now().isoformat(),
                "validator_version": "1.0.0",
                "total_files_analyzed": total_files,
                "files_with_processing": processed_files,
            },
            "overall_statistics": {
                "average_quality_improvement": avg_improvement,
                "files_meeting_maritime_standards": len(
                    [
                        r
                        for r in validation_reports
                        if r.comparison_result
                        and r.comparison_result.passes_maritime_standards
                    ]
                ),
                "files_certified_for_forensic_use": len(
                    [r for r in validation_reports if r.quality_certificate]
                ),
                "processing_effectiveness_distribution": self._get_effectiveness_distribution(
                    validation_reports
                ),
            },
            "communication_type_breakdown": comm_type_stats,
            "detailed_validation_results": [],
        }

        # Add detailed results
        for report in validation_reports:
            detailed_result = {
                "file_path": report.file_path,
                "communication_type": report.communication_type,
                "validation_timestamp": report.timestamp.isoformat(),
                "processed_file_path": report.isolated_file_path,
                "quality_certificate": report.quality_certificate,
                "recommendations": report.recommendations,
            }

            if report.comparison_result:
                detailed_result.update(
                    {
                        "original_quality_score": report.comparison_result.original_metrics.perceived_quality_score,
                        "processed_quality_score": report.comparison_result.processed_metrics.perceived_quality_score,
                        "quality_improvement_score": report.comparison_result.quality_improvement_score,
                        "processing_effectiveness": report.comparison_result.processing_effectiveness,
                        "snr_improvement_db": report.comparison_result.snr_improvement_db,
                        "passes_maritime_standards": report.comparison_result.passes_maritime_standards,
                        "validation_notes": report.comparison_result.validation_notes,
                    }
                )

            comprehensive_report["detailed_validation_results"].append(detailed_result)

        # Save report
        with open(report_file, "w") as f:
            json.dump(comprehensive_report, f, indent=2, default=str)

        self.logger.info(f"Comprehensive validation report saved to: {report_file}")
        return str(report_file)

    def _get_effectiveness_distribution(
        self, validation_reports: List[ValidationReport]
    ) -> Dict[str, int]:
        """Get distribution of processing effectiveness ratings."""
        distribution = {
            "excellent": 0,
            "good": 0,
            "fair": 0,
            "poor": 0,
            "not_processed": 0,
        }

        for report in validation_reports:
            if report.comparison_result:
                effectiveness = report.comparison_result.processing_effectiveness
                if effectiveness in distribution:
                    distribution[effectiveness] += 1

        return distribution


def main():
    """Main quality validator functionality."""
    import argparse

    parser = argparse.ArgumentParser(description="Maritime Audio Quality Validator")
    parser.add_argument("--file", help="Single audio file to validate")
    parser.add_argument("--processed", help="Processed version for comparison")
    parser.add_argument(
        "--batch", help="Batch file containing list of files to validate"
    )
    parser.add_argument("--config", help="Configuration file path")
    parser.add_argument(
        "--output-dir",
        default="validation_results",
        help="Output directory for results",
    )
    parser.add_argument(
        "--visualize", action="store_true", help="Generate quality visualizations"
    )

    args = parser.parse_args()

    try:
        validator = MaritimeAudioQualityValidator(config_file=args.config)

        if args.file:
            # Validate single file
            if args.processed and Path(args.processed).exists():
                comparison_result = validator.compare_audio_files(
                    args.file, args.processed
                )
                print(
                    f"Quality Improvement Score: {comparison_result.quality_improvement_score:.3f}"
                )
                print(
                    f"Processing Effectiveness: {comparison_result.processing_effectiveness}"
                )
                print(
                    f"Passes Maritime Standards: {comparison_result.passes_maritime_standards}"
                )

                if args.visualize:
                    viz_path = (
                        Path(args.output_dir)
                        / f"quality_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                    )
                    validator.generate_quality_visualization(
                        comparison_result, str(viz_path)
                    )
                    print(f"Visualization saved to: {viz_path}")

            else:
                metrics = validator.analyze_audio_quality(args.file)
                print(f"Perceived Quality Score: {metrics.perceived_quality_score:.3f}")
                print(f"SNR: {metrics.snr_db:.1f} dB")
                print(f"Intelligibility: {metrics.intelligibility_score:.3f}")
                print(f"Speech Clarity: {metrics.speech_clarity_score:.3f}")

        elif args.batch:
            # Validate batch file
            batch_files = []
            with open(args.batch, "r") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        file_path = line.split("|")[0] if "|" in line else line
                        if Path(file_path).exists():
                            batch_files.append(file_path)

            validation_reports = validator.validate_batch_files(batch_files)
            report_path = validator.generate_comprehensive_report(
                validation_reports, args.output_dir
            )
            print(f"Batch validation completed. Report saved to: {report_path}")

        else:
            print("Please specify --file or --batch option")

    except Exception as e:
        print(f"❌ Quality validator error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
