#!/usr/bin/env python3
"""
Audio Quality Enhancement Validator

Specialized module for measuring and validating audio quality improvements from
the ElevenLabs noise suppression pipeline. Focuses on maritime VHF communications
and RF signal processing quality metrics.

References:
- elevenlabs_integration.py: Noise suppression processing
- intelligibility_analyzer.py: Quality assessment integration
"""

import json
import logging
import os
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import scipy.io.wavfile as wavfile
import scipy.signal as signal

# Audio processing libraries
try:
    import librosa
    import soundfile as sf

    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logging.warning("librosa not available - some quality metrics will be limited")

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from intelligibility_analyzer import IntelligibilityAnalyzer
except ImportError:
    IntelligibilityAnalyzer = None
    logging.warning(
        "IntelligibilityAnalyzer not available - some metrics will be unavailable"
    )

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class AudioQualityMetrics:
    """Comprehensive audio quality metrics"""

    # Basic metrics
    snr_db: float
    thd_percent: float
    dynamic_range_db: float
    peak_level_db: float
    rms_level_db: float

    # Spectral metrics
    spectral_centroid_hz: float
    spectral_bandwidth_hz: float
    spectral_rolloff_hz: float
    spectral_flatness: float

    # Voice-specific metrics
    voice_activity_ratio: float
    intelligibility_score: Optional[float]
    clarity_score: float

    # Maritime VHF specific metrics
    vhf_band_power_ratio: float  # Power in 300-3400 Hz range
    interference_level_db: float
    modulation_quality: float

    # Enhancement metrics (before vs after)
    noise_reduction_db: Optional[float]
    quality_improvement_score: Optional[float]


@dataclass
class QualityValidationResult:
    """Result of audio quality validation"""

    original_file: str
    processed_file: Optional[str]
    original_metrics: AudioQualityMetrics
    processed_metrics: Optional[AudioQualityMetrics]
    improvement_metrics: Dict[str, float]
    overall_score: float
    passed_validation: bool
    validation_criteria: Dict[str, bool]
    processing_time: float
    metadata: Dict[str, Any]
    timestamp: str


class AudioQualityEnhancementValidator:
    """Audio quality validation for ElevenLabs noise suppression pipeline"""

    # Maritime VHF communication frequency range (300-3400 Hz typical)
    VHF_VOICE_FREQ_RANGE = (300, 3400)

    # Quality validation thresholds
    QUALITY_THRESHOLDS = {
        "min_snr_improvement": 3.0,  # Minimum SNR improvement in dB
        "min_noise_reduction": 5.0,  # Minimum noise reduction in dB
        "min_intelligibility_improvement": 0.1,  # Minimum intelligibility improvement
        "max_thd_increase": 2.0,  # Maximum THD increase allowed (%)
        "min_voice_activity_ratio": 0.1,  # Minimum voice activity expected
        "min_vhf_band_power": 0.3,  # Minimum power in VHF voice band
        "max_processing_artifacts": -40.0,  # Maximum processing artifact level (dB)
    }

    # Malta-specific adjustments for Mediterranean maritime environment
    MALTA_ADJUSTMENTS = {
        "expected_interference_level": -35.0,  # dB, typical interference from Med traffic
        "target_voice_clarity": 0.8,  # Target clarity score for Malta operations
        "preferred_snr_range": (15.0, 35.0),  # Optimal SNR range for Malta maritime
        "frequency_emphasis": (800, 2800),  # Emphasized frequency range for clarity
    }

    def __init__(self, config: Optional[Dict] = None):
        """Initialize audio quality validator"""
        self.config = {**self.QUALITY_THRESHOLDS, **(config or {})}

        # Initialize intelligibility analyzer if available
        self.intelligibility_analyzer = None
        if IntelligibilityAnalyzer:
            try:
                self.intelligibility_analyzer = IntelligibilityAnalyzer()
            except Exception as e:
                logger.warning(f"Could not initialize IntelligibilityAnalyzer: {e}")

        logger.info("Audio Quality Enhancement Validator initialized")

    def load_audio(self, audio_file: str) -> Tuple[np.ndarray, int]:
        """Load audio file and return data with sample rate"""
        try:
            if LIBROSA_AVAILABLE:
                # Use librosa for better format support
                data, sr = librosa.load(audio_file, sr=None, mono=True)
                return data, sr
            else:
                # Fallback to scipy
                sr, data = wavfile.read(audio_file)

                # Convert to float and normalize
                if data.dtype == np.int16:
                    data = data.astype(np.float32) / 32768.0
                elif data.dtype == np.int32:
                    data = data.astype(np.float32) / 2147483648.0

                # Ensure mono
                if len(data.shape) > 1:
                    data = np.mean(data, axis=1)

                return data, sr

        except Exception as e:
            logger.error(f"Failed to load audio file {audio_file}: {e}")
            raise

    def calculate_snr(
        self,
        audio_data: np.ndarray,
        sr: int,
        voice_freq_range: Optional[Tuple[float, float]] = None,
    ) -> float:
        """Calculate Signal-to-Noise Ratio focused on voice frequencies"""
        if voice_freq_range is None:
            voice_freq_range = self.VHF_VOICE_FREQ_RANGE

        try:
            # Get frequency domain representation
            freqs, psd = signal.welch(audio_data, sr, nperseg=2048)

            # Find voice frequency indices
            voice_start_idx = np.argmin(np.abs(freqs - voice_freq_range[0]))
            voice_end_idx = np.argmin(np.abs(freqs - voice_freq_range[1]))

            # Calculate signal power in voice band
            signal_power = np.mean(psd[voice_start_idx:voice_end_idx])

            # Calculate noise power outside voice band (high frequencies)
            noise_start_idx = np.argmin(np.abs(freqs - 4000))  # Above voice band
            noise_power = np.mean(psd[noise_start_idx:])

            # Calculate SNR in dB
            snr_db = 10 * np.log10(signal_power / (noise_power + 1e-10))
            return float(snr_db)

        except Exception as e:
            logger.warning(f"SNR calculation failed: {e}")
            return 0.0

    def calculate_thd(self, audio_data: np.ndarray, sr: int) -> float:
        """Calculate Total Harmonic Distortion"""
        try:
            # Find the fundamental frequency (basic pitch detection)
            freqs, psd = signal.welch(audio_data, sr, nperseg=2048)

            # Find dominant frequency in voice range
            voice_start_idx = np.argmin(np.abs(freqs - self.VHF_VOICE_FREQ_RANGE[0]))
            voice_end_idx = np.argmin(np.abs(freqs - self.VHF_VOICE_FREQ_RANGE[1]))

            voice_band_psd = psd[voice_start_idx:voice_end_idx]
            voice_band_freqs = freqs[voice_start_idx:voice_end_idx]

            # Find peak frequency
            peak_idx = np.argmax(voice_band_psd)
            fundamental_freq = voice_band_freqs[peak_idx]

            if fundamental_freq < 100 or fundamental_freq > 1000:
                return 0.0  # Invalid fundamental frequency

            # Calculate harmonics power
            harmonics_power = 0
            fundamental_power = voice_band_psd[peak_idx]

            for harmonic in range(2, 6):  # 2nd to 5th harmonics
                harmonic_freq = fundamental_freq * harmonic
                if harmonic_freq < sr / 2:
                    harmonic_idx = np.argmin(np.abs(freqs - harmonic_freq))
                    harmonics_power += psd[harmonic_idx]

            # Calculate THD as percentage
            thd_percent = 100 * np.sqrt(harmonics_power / (fundamental_power + 1e-10))
            return float(thd_percent)

        except Exception as e:
            logger.warning(f"THD calculation failed: {e}")
            return 0.0

    def calculate_spectral_metrics(
        self, audio_data: np.ndarray, sr: int
    ) -> Dict[str, float]:
        """Calculate spectral characteristics"""
        try:
            if LIBROSA_AVAILABLE:
                # Use librosa for more accurate spectral features
                spectral_centroids = librosa.feature.spectral_centroid(
                    y=audio_data, sr=sr
                )[0]
                spectral_bandwidth = librosa.feature.spectral_bandwidth(
                    y=audio_data, sr=sr
                )[0]
                spectral_rolloff = librosa.feature.spectral_rolloff(
                    y=audio_data, sr=sr
                )[0]
                spectral_flatness = librosa.feature.spectral_flatness(y=audio_data)[0]

                return {
                    "spectral_centroid_hz": float(np.mean(spectral_centroids)),
                    "spectral_bandwidth_hz": float(np.mean(spectral_bandwidth)),
                    "spectral_rolloff_hz": float(np.mean(spectral_rolloff)),
                    "spectral_flatness": float(np.mean(spectral_flatness)),
                }
            else:
                # Basic spectral analysis using scipy
                freqs, psd = signal.welch(audio_data, sr, nperseg=2048)

                # Spectral centroid
                spectral_centroid = np.sum(freqs * psd) / np.sum(psd)

                # Spectral rolloff (95% of energy)
                cumsum_psd = np.cumsum(psd)
                total_energy = cumsum_psd[-1]
                rolloff_idx = np.argmax(cumsum_psd >= 0.95 * total_energy)
                spectral_rolloff = freqs[rolloff_idx]

                # Spectral flatness (geometric mean / arithmetic mean)
                geometric_mean = np.exp(np.mean(np.log(psd + 1e-10)))
                arithmetic_mean = np.mean(psd)
                spectral_flatness = geometric_mean / arithmetic_mean

                return {
                    "spectral_centroid_hz": float(spectral_centroid),
                    "spectral_bandwidth_hz": 0.0,  # Not available without librosa
                    "spectral_rolloff_hz": float(spectral_rolloff),
                    "spectral_flatness": float(spectral_flatness),
                }

        except Exception as e:
            logger.warning(f"Spectral metrics calculation failed: {e}")
            return {
                "spectral_centroid_hz": 0.0,
                "spectral_bandwidth_hz": 0.0,
                "spectral_rolloff_hz": 0.0,
                "spectral_flatness": 0.0,
            }

    def calculate_voice_metrics(
        self, audio_data: np.ndarray, sr: int
    ) -> Dict[str, float]:
        """Calculate voice-specific quality metrics"""
        try:
            # Simple voice activity detection based on energy and spectral characteristics
            frame_length = int(0.025 * sr)  # 25ms frames
            hop_length = int(0.010 * sr)  # 10ms hop

            frames = (
                librosa.util.frame(
                    audio_data, frame_length=frame_length, hop_length=hop_length
                )
                if LIBROSA_AVAILABLE
                else None
            )

            if frames is not None:
                # Calculate frame energies
                frame_energies = np.sum(frames**2, axis=0)
                energy_threshold = np.percentile(
                    frame_energies, 30
                )  # Bottom 30% is likely silence
                voice_frames = frame_energies > energy_threshold
                voice_activity_ratio = np.mean(voice_frames)
            else:
                # Fallback: simple energy-based VAD
                frame_size = frame_length
                num_frames = len(audio_data) // frame_size
                frame_energies = []

                for i in range(num_frames):
                    start = i * frame_size
                    end = start + frame_size
                    frame_energy = np.sum(audio_data[start:end] ** 2)
                    frame_energies.append(frame_energy)

                frame_energies = np.array(frame_energies)
                energy_threshold = np.percentile(frame_energies, 30)
                voice_activity_ratio = np.mean(frame_energies > energy_threshold)

            # Clarity score based on spectral characteristics
            freqs, psd = signal.welch(audio_data, sr, nperseg=2048)

            # Voice clarity: ratio of mid-frequencies to full spectrum
            mid_freq_start = np.argmin(np.abs(freqs - 500))
            mid_freq_end = np.argmin(np.abs(freqs - 2000))
            mid_freq_power = np.mean(psd[mid_freq_start:mid_freq_end])
            total_power = np.mean(psd)
            clarity_score = mid_freq_power / (total_power + 1e-10)

            # Intelligibility score (if analyzer available)
            intelligibility_score = None
            if self.intelligibility_analyzer:
                try:
                    intelligibility_score = self.intelligibility_analyzer.analyze_audio(
                        audio_data, sr
                    )
                except Exception as e:
                    logger.warning(f"Intelligibility analysis failed: {e}")

            return {
                "voice_activity_ratio": float(voice_activity_ratio),
                "intelligibility_score": intelligibility_score,
                "clarity_score": float(clarity_score),
            }

        except Exception as e:
            logger.warning(f"Voice metrics calculation failed: {e}")
            return {
                "voice_activity_ratio": 0.0,
                "intelligibility_score": None,
                "clarity_score": 0.0,
            }

    def calculate_maritime_vhf_metrics(
        self, audio_data: np.ndarray, sr: int
    ) -> Dict[str, float]:
        """Calculate maritime VHF-specific quality metrics"""
        try:
            freqs, psd = signal.welch(audio_data, sr, nperseg=2048)

            # VHF voice band power ratio (300-3400 Hz)
            vhf_start_idx = np.argmin(np.abs(freqs - self.VHF_VOICE_FREQ_RANGE[0]))
            vhf_end_idx = np.argmin(np.abs(freqs - self.VHF_VOICE_FREQ_RANGE[1]))

            vhf_power = np.sum(psd[vhf_start_idx:vhf_end_idx])
            total_power = np.sum(psd)
            vhf_band_power_ratio = vhf_power / (total_power + 1e-10)

            # Interference level (power outside VHF band)
            interference_power = total_power - vhf_power
            interference_level_db = 10 * np.log10(
                interference_power / (vhf_power + 1e-10)
            )

            # Modulation quality (based on amplitude variations in VHF band)
            vhf_signal = signal.hilbert(audio_data)
            envelope = np.abs(vhf_signal)

            # Smooth envelope to get modulation
            from scipy.ndimage import uniform_filter1d

            smooth_envelope = uniform_filter1d(
                envelope, size=int(sr * 0.01)
            )  # 10ms smoothing

            # Modulation depth
            modulation_depth = (np.max(smooth_envelope) - np.min(smooth_envelope)) / (
                np.max(smooth_envelope) + 1e-10
            )

            # Modulation quality score (0-1, higher is better)
            modulation_quality = np.clip(modulation_depth, 0, 1)

            return {
                "vhf_band_power_ratio": float(vhf_band_power_ratio),
                "interference_level_db": float(interference_level_db),
                "modulation_quality": float(modulation_quality),
            }

        except Exception as e:
            logger.warning(f"Maritime VHF metrics calculation failed: {e}")
            return {
                "vhf_band_power_ratio": 0.0,
                "interference_level_db": 0.0,
                "modulation_quality": 0.0,
            }

    def calculate_comprehensive_metrics(
        self, audio_data: np.ndarray, sr: int
    ) -> AudioQualityMetrics:
        """Calculate all audio quality metrics"""
        try:
            # Basic metrics
            snr_db = self.calculate_snr(audio_data, sr)
            thd_percent = self.calculate_thd(audio_data, sr)

            # Dynamic range and levels
            peak_level_db = 20 * np.log10(np.max(np.abs(audio_data)) + 1e-10)
            rms_level_db = 20 * np.log10(np.sqrt(np.mean(audio_data**2)) + 1e-10)
            dynamic_range_db = peak_level_db - rms_level_db

            # Spectral metrics
            spectral_metrics = self.calculate_spectral_metrics(audio_data, sr)

            # Voice metrics
            voice_metrics = self.calculate_voice_metrics(audio_data, sr)

            # Maritime VHF metrics
            vhf_metrics = self.calculate_maritime_vhf_metrics(audio_data, sr)

            return AudioQualityMetrics(
                # Basic metrics
                snr_db=snr_db,
                thd_percent=thd_percent,
                dynamic_range_db=dynamic_range_db,
                peak_level_db=peak_level_db,
                rms_level_db=rms_level_db,
                # Spectral metrics
                spectral_centroid_hz=spectral_metrics["spectral_centroid_hz"],
                spectral_bandwidth_hz=spectral_metrics["spectral_bandwidth_hz"],
                spectral_rolloff_hz=spectral_metrics["spectral_rolloff_hz"],
                spectral_flatness=spectral_metrics["spectral_flatness"],
                # Voice metrics
                voice_activity_ratio=voice_metrics["voice_activity_ratio"],
                intelligibility_score=voice_metrics["intelligibility_score"],
                clarity_score=voice_metrics["clarity_score"],
                # Maritime VHF metrics
                vhf_band_power_ratio=vhf_metrics["vhf_band_power_ratio"],
                interference_level_db=vhf_metrics["interference_level_db"],
                modulation_quality=vhf_metrics["modulation_quality"],
                # Enhancement metrics (calculated later)
                noise_reduction_db=None,
                quality_improvement_score=None,
            )

        except Exception as e:
            logger.error(f"Comprehensive metrics calculation failed: {e}")
            raise

    def calculate_improvement_metrics(
        self,
        original_metrics: AudioQualityMetrics,
        processed_metrics: AudioQualityMetrics,
    ) -> Dict[str, float]:
        """Calculate improvement metrics between original and processed audio"""
        improvements = {}

        try:
            # SNR improvement
            improvements["snr_improvement_db"] = (
                processed_metrics.snr_db - original_metrics.snr_db
            )

            # Noise reduction (based on interference level improvement)
            improvements["noise_reduction_db"] = (
                original_metrics.interference_level_db
                - processed_metrics.interference_level_db
            )

            # Clarity improvement
            improvements["clarity_improvement"] = (
                processed_metrics.clarity_score - original_metrics.clarity_score
            )

            # Voice activity improvement
            improvements["voice_activity_improvement"] = (
                processed_metrics.voice_activity_ratio
                - original_metrics.voice_activity_ratio
            )

            # Intelligibility improvement (if available)
            if (
                original_metrics.intelligibility_score is not None
                and processed_metrics.intelligibility_score is not None
            ):
                improvements["intelligibility_improvement"] = (
                    processed_metrics.intelligibility_score
                    - original_metrics.intelligibility_score
                )

            # VHF band power improvement
            improvements["vhf_band_power_improvement"] = (
                processed_metrics.vhf_band_power_ratio
                - original_metrics.vhf_band_power_ratio
            )

            # THD change (negative is better)
            improvements["thd_change_percent"] = (
                processed_metrics.thd_percent - original_metrics.thd_percent
            )

            # Overall quality improvement score (weighted combination)
            weights = {
                "snr_improvement_db": 0.3,
                "noise_reduction_db": 0.25,
                "clarity_improvement": 0.2,
                "voice_activity_improvement": 0.15,
                "vhf_band_power_improvement": 0.1,
            }

            weighted_score = 0
            total_weight = 0

            for metric, weight in weights.items():
                if metric in improvements:
                    # Normalize improvements to 0-1 scale
                    normalized_value = np.clip(improvements[metric] / 10.0, -1, 1)
                    weighted_score += weight * normalized_value
                    total_weight += weight

            if total_weight > 0:
                improvements["overall_improvement_score"] = (
                    weighted_score / total_weight
                )
            else:
                improvements["overall_improvement_score"] = 0.0

        except Exception as e:
            logger.warning(f"Improvement metrics calculation failed: {e}")

        return improvements

    def validate_enhancement(
        self, original_file: str, processed_file: Optional[str] = None
    ) -> QualityValidationResult:
        """
        Validate audio enhancement comparing original vs processed audio.

        Args:
            original_file: Path to original audio file
            processed_file: Path to processed audio file (optional)

        Returns:
            QualityValidationResult with comprehensive analysis
        """
        start_time = datetime.now()

        try:
            logger.info(f"Validating audio enhancement: {original_file}")

            # Load and analyze original audio
            original_data, sr = self.load_audio(original_file)
            original_metrics = self.calculate_comprehensive_metrics(original_data, sr)

            # Load and analyze processed audio (if provided)
            processed_metrics = None
            improvement_metrics = {}

            if processed_file and os.path.exists(processed_file):
                processed_data, processed_sr = self.load_audio(processed_file)

                # Ensure same sample rate
                if processed_sr != sr:
                    logger.warning(f"Sample rate mismatch: {sr} vs {processed_sr}")
                    if LIBROSA_AVAILABLE:
                        processed_data = librosa.resample(
                            processed_data, orig_sr=processed_sr, target_sr=sr
                        )

                processed_metrics = self.calculate_comprehensive_metrics(
                    processed_data, sr
                )
                improvement_metrics = self.calculate_improvement_metrics(
                    original_metrics, processed_metrics
                )

                # Update enhancement metrics in processed_metrics
                processed_metrics.noise_reduction_db = improvement_metrics.get(
                    "noise_reduction_db"
                )
                processed_metrics.quality_improvement_score = improvement_metrics.get(
                    "overall_improvement_score"
                )

            # Validation criteria
            validation_criteria = self._evaluate_validation_criteria(
                original_metrics, processed_metrics, improvement_metrics
            )

            # Overall validation score
            overall_score = self._calculate_overall_score(
                original_metrics, processed_metrics, improvement_metrics
            )

            # Check if validation passed
            passed_validation = (
                all(validation_criteria.values()) if processed_file else False
            )

            # Processing time
            processing_time = (datetime.now() - start_time).total_seconds()

            result = QualityValidationResult(
                original_file=original_file,
                processed_file=processed_file,
                original_metrics=original_metrics,
                processed_metrics=processed_metrics,
                improvement_metrics=improvement_metrics,
                overall_score=overall_score,
                passed_validation=passed_validation,
                validation_criteria=validation_criteria,
                processing_time=processing_time,
                metadata={
                    "sample_rate": sr,
                    "audio_duration": len(original_data) / sr,
                    "librosa_available": LIBROSA_AVAILABLE,
                    "intelligibility_analyzer_available": self.intelligibility_analyzer
                    is not None,
                },
                timestamp=datetime.now().isoformat(),
            )

            logger.info(
                f"Validation completed: Score {overall_score:.3f}, "
                f"Passed: {'Yes' if passed_validation else 'No'}"
            )

            return result

        except Exception as e:
            logger.error(f"Validation failed: {e}")

            # Return error result
            processing_time = (datetime.now() - start_time).total_seconds()

            return QualityValidationResult(
                original_file=original_file,
                processed_file=processed_file,
                original_metrics=AudioQualityMetrics(
                    snr_db=0,
                    thd_percent=0,
                    dynamic_range_db=0,
                    peak_level_db=0,
                    rms_level_db=0,
                    spectral_centroid_hz=0,
                    spectral_bandwidth_hz=0,
                    spectral_rolloff_hz=0,
                    spectral_flatness=0,
                    voice_activity_ratio=0,
                    intelligibility_score=None,
                    clarity_score=0,
                    vhf_band_power_ratio=0,
                    interference_level_db=0,
                    modulation_quality=0,
                    noise_reduction_db=None,
                    quality_improvement_score=None,
                ),
                processed_metrics=None,
                improvement_metrics={},
                overall_score=0.0,
                passed_validation=False,
                validation_criteria={"error": False},
                processing_time=processing_time,
                metadata={"error": str(e)},
                timestamp=datetime.now().isoformat(),
            )

    def _evaluate_validation_criteria(
        self,
        original_metrics: AudioQualityMetrics,
        processed_metrics: Optional[AudioQualityMetrics],
        improvement_metrics: Dict[str, float],
    ) -> Dict[str, bool]:
        """Evaluate validation criteria against thresholds"""
        criteria = {}

        # Original audio criteria
        criteria["sufficient_voice_activity"] = (
            original_metrics.voice_activity_ratio
            >= self.config["min_voice_activity_ratio"]
        )
        criteria["sufficient_vhf_power"] = (
            original_metrics.vhf_band_power_ratio >= self.config["min_vhf_band_power"]
        )

        if processed_metrics and improvement_metrics:
            # Improvement criteria
            criteria["snr_improved"] = (
                improvement_metrics.get("snr_improvement_db", 0)
                >= self.config["min_snr_improvement"]
            )
            criteria["noise_reduced"] = (
                improvement_metrics.get("noise_reduction_db", 0)
                >= self.config["min_noise_reduction"]
            )
            criteria["thd_not_degraded"] = (
                improvement_metrics.get("thd_change_percent", 0)
                <= self.config["max_thd_increase"]
            )

            # Intelligibility improvement (if available)
            if improvement_metrics.get("intelligibility_improvement") is not None:
                criteria["intelligibility_improved"] = (
                    improvement_metrics["intelligibility_improvement"]
                    >= self.config["min_intelligibility_improvement"]
                )

            # Malta-specific criteria
            malta_snr_range = self.MALTA_ADJUSTMENTS["preferred_snr_range"]
            criteria["malta_snr_optimal"] = (
                malta_snr_range[0] <= processed_metrics.snr_db <= malta_snr_range[1]
            )

            criteria["malta_clarity_target"] = (
                processed_metrics.clarity_score
                >= self.MALTA_ADJUSTMENTS["target_voice_clarity"]
            )

        return criteria

    def _calculate_overall_score(
        self,
        original_metrics: AudioQualityMetrics,
        processed_metrics: Optional[AudioQualityMetrics],
        improvement_metrics: Dict[str, float],
    ) -> float:
        """Calculate overall quality score (0-1)"""
        try:
            # Base score from original quality
            base_score = 0.3 * min(
                original_metrics.snr_db / 20.0, 1.0
            )  # SNR contribution
            base_score += 0.2 * original_metrics.voice_activity_ratio  # Voice activity
            base_score += 0.1 * original_metrics.vhf_band_power_ratio  # VHF band power

            if processed_metrics and improvement_metrics:
                # Improvement score
                improvement_score = 0

                # SNR improvement (0.25 weight)
                snr_improvement = improvement_metrics.get("snr_improvement_db", 0)
                improvement_score += 0.25 * min(snr_improvement / 10.0, 1.0)

                # Noise reduction (0.2 weight)
                noise_reduction = improvement_metrics.get("noise_reduction_db", 0)
                improvement_score += 0.2 * min(noise_reduction / 10.0, 1.0)

                # Clarity improvement (0.15 weight)
                clarity_improvement = improvement_metrics.get("clarity_improvement", 0)
                improvement_score += 0.15 * min(clarity_improvement * 2, 1.0)

                # Overall improvement score from metrics
                overall_improvement = improvement_metrics.get(
                    "overall_improvement_score", 0
                )
                improvement_score += 0.4 * max(overall_improvement, 0)

                # Combine base and improvement scores
                total_score = 0.4 * base_score + 0.6 * improvement_score
            else:
                # No processed audio - only base score
                total_score = base_score

            return float(np.clip(total_score, 0, 1))

        except Exception as e:
            logger.warning(f"Overall score calculation failed: {e}")
            return 0.0

    def validate_batch(
        self, audio_pairs: List[Tuple[str, Optional[str]]]
    ) -> List[QualityValidationResult]:
        """Validate multiple audio file pairs"""
        results = []

        logger.info(f"Starting batch validation of {len(audio_pairs)} audio pairs")

        for i, (original_file, processed_file) in enumerate(audio_pairs):
            try:
                logger.info(
                    f"Processing pair {i+1}/{len(audio_pairs)}: {Path(original_file).name}"
                )
                result = self.validate_enhancement(original_file, processed_file)
                results.append(result)

            except Exception as e:
                logger.error(f"Failed to validate pair {i+1}: {e}")
                continue

        logger.info(f"Batch validation completed: {len(results)} results")
        return results

    def generate_quality_report(
        self, results: List[QualityValidationResult], output_file: str
    ) -> Dict[str, Any]:
        """Generate comprehensive quality report"""
        try:
            # Calculate summary statistics
            successful_results = [r for r in results if r.processed_metrics is not None]

            if successful_results:
                avg_snr_improvement = np.mean(
                    [
                        r.improvement_metrics.get("snr_improvement_db", 0)
                        for r in successful_results
                    ]
                )

                avg_noise_reduction = np.mean(
                    [
                        r.improvement_metrics.get("noise_reduction_db", 0)
                        for r in successful_results
                    ]
                )

                avg_overall_score = np.mean(
                    [r.overall_score for r in successful_results]
                )

                pass_rate = np.mean([r.passed_validation for r in successful_results])
            else:
                avg_snr_improvement = 0
                avg_noise_reduction = 0
                avg_overall_score = 0
                pass_rate = 0

            # Generate report
            report = {
                "summary": {
                    "total_files": len(results),
                    "successful_validations": len(successful_results),
                    "pass_rate": float(pass_rate),
                    "average_snr_improvement_db": float(avg_snr_improvement),
                    "average_noise_reduction_db": float(avg_noise_reduction),
                    "average_overall_score": float(avg_overall_score),
                },
                "thresholds_used": self.config,
                "malta_adjustments": self.MALTA_ADJUSTMENTS,
                "detailed_results": [asdict(result) for result in results],
                "timestamp": datetime.now().isoformat(),
            }

            # Export to file
            with open(output_file, "w") as f:
                json.dump(report, f, indent=2, default=str)

            logger.info(f"Quality report exported to: {output_file}")
            return report

        except Exception as e:
            logger.error(f"Failed to generate quality report: {e}")
            return {}


def main():
    """Command line interface for audio quality validation"""
    import argparse

    parser = argparse.ArgumentParser(description="Audio Quality Enhancement Validator")
    parser.add_argument("original", help="Original audio file path")
    parser.add_argument("--processed", help="Processed audio file path")
    parser.add_argument(
        "--output",
        default="quality_validation_result.json",
        help="Output file for validation results",
    )
    parser.add_argument(
        "--batch", help="JSON file with list of audio pairs for batch processing"
    )
    parser.add_argument(
        "--malta-mode",
        action="store_true",
        help="Use Malta-specific quality thresholds",
    )

    args = parser.parse_args()

    # Initialize validator
    config = {}
    if args.malta_mode:
        config.update(
            {
                "min_snr_improvement": 2.0,  # Lower threshold for Malta conditions
                "target_voice_clarity": 0.85,  # Higher clarity target
            }
        )

    validator = AudioQualityEnhancementValidator(config)

    if args.batch:
        # Batch processing
        try:
            with open(args.batch, "r") as f:
                audio_pairs = json.load(f)

            results = validator.validate_batch(audio_pairs)
            report = validator.generate_quality_report(results, args.output)

            print("\nBatch Validation Results:")
            print(f"Total files: {report['summary']['total_files']}")
            print(f"Pass rate: {report['summary']['pass_rate']:.1%}")
            print(
                f"Average SNR improvement: {report['summary']['average_snr_improvement_db']:.1f}dB"
            )
            print(
                f"Average noise reduction: {report['summary']['average_noise_reduction_db']:.1f}dB"
            )

        except Exception as e:
            print(f"Batch processing failed: {e}")
            return 1
    else:
        # Single file validation
        result = validator.validate_enhancement(args.original, args.processed)

        # Export result
        with open(args.output, "w") as f:
            json.dump(asdict(result), f, indent=2, default=str)

        # Print summary
        print("\nAudio Quality Validation Results:")
        print(f"File: {Path(args.original).name}")
        print(f"Overall Score: {result.overall_score:.3f}")
        print(f"Validation Passed: {'Yes' if result.passed_validation else 'No'}")

        if result.processed_metrics:
            print(
                f"SNR Improvement: {result.improvement_metrics.get('snr_improvement_db', 0):.1f}dB"
            )
            print(
                f"Noise Reduction: {result.improvement_metrics.get('noise_reduction_db', 0):.1f}dB"
            )

        print(f"Results saved to: {args.output}")

    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
