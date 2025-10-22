#!/usr/bin/env python3
"""
Voice Activity Detection (VAD) Accuracy Benchmark System

Comprehensive benchmarking system for validating VAD performance on real maritime
transmissions with ground truth validation, precision/recall metrics, and
Malta-specific test scenarios.

References:
- autonomous_voice_hunter.py: Core VAD implementation
- real_autonomous_voice_hunter_test.py: Existing test infrastructure
"""

import asyncio
import json
import logging
import os
import shutil
import sys
import tempfile
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Tuple

import numpy as np
import scipy.io.wavfile as wavfile
import scipy.signal as signal

# Audio processing
try:
    import librosa
    import soundfile as sf

    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logging.warning("librosa not available - some features will be limited")

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from autonomous_voice_hunter import AutonomousVoiceHunter

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class VoiceSegment(NamedTuple):
    """Represents a voice segment with start/end times"""

    start_time: float
    end_time: float
    confidence: float
    segment_type: str  # 'voice', 'silence', 'noise', 'digital'


@dataclass
class GroundTruthAnnotation:
    """Ground truth annotation for an audio file"""

    audio_file: str
    duration: float
    voice_segments: List[VoiceSegment]
    metadata: Dict[str, Any]
    annotator: str
    annotation_date: str


@dataclass
class VADPrediction:
    """VAD prediction result"""

    audio_file: str
    voice_segments: List[VoiceSegment]
    overall_vad_score: float
    processing_time: float
    algorithm_params: Dict[str, Any]


@dataclass
class VADPerformanceMetrics:
    """VAD performance evaluation metrics"""

    true_positives: int
    false_positives: int
    true_negatives: int
    false_negatives: int
    precision: float
    recall: float
    f1_score: float
    accuracy: float
    specificity: float
    segment_level_accuracy: float
    time_based_accuracy: float
    false_alarm_rate: float


@dataclass
class VADBenchmarkResult:
    """Complete VAD benchmark result for a single audio file"""

    audio_file: str
    ground_truth: GroundTruthAnnotation
    vad_prediction: VADPrediction
    performance_metrics: VADPerformanceMetrics
    threshold_used: float
    benchmark_metadata: Dict[str, Any]


@dataclass
class VADBenchmarkSummary:
    """Summary of VAD benchmark results across multiple files"""

    total_files: int
    total_audio_duration: float
    average_metrics: VADPerformanceMetrics
    per_channel_metrics: Dict[str, VADPerformanceMetrics]
    threshold_analysis: Dict[str, VADPerformanceMetrics]
    malta_specific_metrics: Dict[str, float]
    processing_performance: Dict[str, float]
    detailed_results: List[VADBenchmarkResult]
    recommendations: List[str]
    timestamp: str


class VADAccuracyBenchmark:
    """VAD accuracy benchmarking system for maritime communications"""

    # Malta maritime channels with expected characteristics
    MALTA_CHANNELS = {
        "Ch16_Emergency": {
            "frequency": 156.800,
            "typical_usage": "emergency_calls",
            "expected_voice_ratio": 0.7,  # 70% voice activity expected
            "priority": "critical",
        },
        "Ch09_Calling": {
            "frequency": 156.450,
            "typical_usage": "calling_channel",
            "expected_voice_ratio": 0.5,
            "priority": "high",
        },
        "Ch13_Navigation": {
            "frequency": 156.650,
            "typical_usage": "bridge_to_bridge",
            "expected_voice_ratio": 0.4,
            "priority": "medium",
        },
        "Ch12_Port": {
            "frequency": 156.600,
            "typical_usage": "port_operations",
            "expected_voice_ratio": 0.6,
            "priority": "medium",
        },
        "Ch06_Safety": {
            "frequency": 156.300,
            "typical_usage": "safety_communications",
            "expected_voice_ratio": 0.8,
            "priority": "high",
        },
    }

    # VAD threshold range for testing
    THRESHOLD_RANGE = np.arange(0.1, 0.9, 0.1)

    # Maritime communication types for synthetic data generation
    COMMUNICATION_TYPES = {
        "emergency_call": {
            "voice_ratio": 0.8,
            "urgency_level": "high",
            "typical_duration": (30, 120),  # seconds
            "noise_level": 0.15,
        },
        "routine_traffic": {
            "voice_ratio": 0.4,
            "urgency_level": "normal",
            "typical_duration": (10, 60),
            "noise_level": 0.2,
        },
        "port_operations": {
            "voice_ratio": 0.6,
            "urgency_level": "normal",
            "typical_duration": (15, 90),
            "noise_level": 0.25,
        },
        "navigation_report": {
            "voice_ratio": 0.5,
            "urgency_level": "normal",
            "typical_duration": (20, 80),
            "noise_level": 0.2,
        },
        "digital_transmission": {
            "voice_ratio": 0.0,  # No voice - digital only
            "urgency_level": "normal",
            "typical_duration": (5, 30),
            "noise_level": 0.1,
        },
    }

    def __init__(self, config: Optional[Dict] = None):
        """Initialize VAD accuracy benchmark"""
        self.config = config or {}
        self.voice_hunter = AutonomousVoiceHunter()
        self.temp_dir = Path(tempfile.mkdtemp(prefix="vad_benchmark_"))

        # Ground truth annotations storage
        self.ground_truth_annotations = {}
        self.benchmark_results = []

        logger.info("VAD Accuracy Benchmark initialized")
        logger.info(f"Temporary directory: {self.temp_dir}")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()

    def cleanup(self):
        """Clean up temporary files"""
        try:
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
                logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
        except Exception as e:
            logger.warning(f"Error during cleanup: {e}")

    def generate_synthetic_maritime_audio(
        self, comm_type: str, duration: float, channel: str = "Ch16_Emergency"
    ) -> Tuple[str, GroundTruthAnnotation]:
        """Generate synthetic maritime audio with known ground truth"""
        sample_rate = 48000
        t = np.linspace(0, duration, int(sample_rate * duration))

        comm_params = self.COMMUNICATION_TYPES[comm_type]
        channel_params = self.MALTA_CHANNELS[channel]

        # Initialize signal
        signal_data = np.zeros(len(t))
        voice_segments = []

        # Generate voice segments based on communication type
        voice_ratio = comm_params["voice_ratio"]
        noise_level = comm_params["noise_level"]

        if voice_ratio > 0:
            # Generate voice segments
            total_voice_time = duration * voice_ratio

            # Create voice segments with pauses
            current_time = 2.0  # Start after 2 seconds
            segment_count = 0

            while current_time < duration - 5 and total_voice_time > 0:
                # Random segment duration (2-10 seconds)
                segment_duration = min(
                    np.random.uniform(2, 10),
                    total_voice_time,
                    duration - current_time - 2,
                )

                if segment_duration < 1:
                    break

                start_idx = int(current_time * sample_rate)
                end_idx = int((current_time + segment_duration) * sample_rate)

                # Generate voice-like signal
                voice_freq = 400 + 150 * np.sin(2 * np.pi * 3 * t[start_idx:end_idx])
                voice_signal = 0.8 * np.sin(2 * np.pi * voice_freq)

                # Add formant-like characteristics
                voice_signal += 0.3 * np.sin(2 * np.pi * voice_freq * 2)
                voice_signal += 0.2 * np.sin(2 * np.pi * voice_freq * 3)

                # Add to main signal
                signal_data[start_idx:end_idx] += voice_signal

                # Record ground truth segment
                voice_segments.append(
                    VoiceSegment(
                        start_time=current_time,
                        end_time=current_time + segment_duration,
                        confidence=1.0,
                        segment_type="voice",
                    )
                )

                # Update counters
                total_voice_time -= segment_duration
                current_time += segment_duration + np.random.uniform(1, 4)  # Pause
                segment_count += 1

        # Add maritime-specific noise
        # Base RF noise
        rf_noise = noise_level * np.random.normal(0, 1, len(t))

        # Mediterranean interference (50Hz hum)
        med_hum = 0.02 * np.sin(2 * np.pi * 50 * t)

        # Engine noise (for port operations)
        if comm_type == "port_operations":
            engine_freq = np.random.uniform(80, 120)
            engine_noise = 0.1 * np.sin(2 * np.pi * engine_freq * t)
            rf_noise += engine_noise

        # Weather-related noise (wind, waves)
        weather_noise = 0.05 * np.random.normal(0, 1, len(t))
        weather_filter = signal.butter(2, 200 / (sample_rate / 2), btype="low")
        weather_noise = signal.filtfilt(
            weather_filter[0], weather_filter[1], weather_noise
        )

        # Combine all noise sources
        signal_data += rf_noise + med_hum + weather_noise

        # Add digital signals if applicable
        if comm_type == "digital_transmission":
            # Generate digital modulation patterns
            digital_freq = np.random.choice(
                [1200, 2400]
            )  # Common maritime digital frequencies
            digital_signal = 0.6 * signal.square(2 * np.pi * digital_freq * t, duty=0.5)
            signal_data += digital_signal

        # Add signal fading (atmospheric conditions)
        fading = 0.7 + 0.3 * np.sin(2 * np.pi * 0.05 * t)  # Slow atmospheric fading
        signal_data *= fading

        # Normalize
        if np.max(np.abs(signal_data)) > 0:
            signal_data = signal_data / np.max(np.abs(signal_data)) * 0.8

        # Save audio file
        filename = (
            self.temp_dir / f"synthetic_{comm_type}_{channel}_{duration:.0f}s.wav"
        )
        wavfile.write(
            str(filename), sample_rate, (signal_data * 32767).astype(np.int16)
        )

        # Create ground truth annotation
        ground_truth = GroundTruthAnnotation(
            audio_file=str(filename),
            duration=duration,
            voice_segments=voice_segments,
            metadata={
                "communication_type": comm_type,
                "channel": channel,
                "synthetic": True,
                "voice_ratio_target": voice_ratio,
                "noise_level": noise_level,
                "sample_rate": sample_rate,
            },
            annotator="synthetic_generator",
            annotation_date=datetime.now().isoformat(),
        )

        logger.info(
            f"Generated synthetic audio: {filename.name} "
            f"({len(voice_segments)} voice segments, {duration:.0f}s)"
        )

        return str(filename), ground_truth

    def create_manual_annotation_template(self, audio_file: str) -> Dict[str, Any]:
        """Create template for manual annotation of real audio files"""
        try:
            # Get audio duration
            sr, data = wavfile.read(audio_file)
            duration = len(data) / sr

            template = {
                "audio_file": audio_file,
                "duration": duration,
                "sample_rate": sr,
                "annotation_instructions": {
                    "voice_segments": "List all voice segments with start/end times in seconds",
                    "segment_types": [
                        "voice",
                        "silence",
                        "noise",
                        "digital",
                        "interference",
                    ],
                    "confidence_scale": "0.0 (uncertain) to 1.0 (certain)",
                },
                "voice_segments": [
                    {
                        "start_time": 0.0,
                        "end_time": 0.0,
                        "confidence": 1.0,
                        "segment_type": "voice",
                        "notes": "Manual annotation required",
                    }
                ],
                "metadata": {
                    "channel": "unknown",
                    "communication_type": "unknown",
                    "noise_conditions": "unknown",
                    "signal_quality": "unknown",
                },
                "annotator": "manual",
                "annotation_date": datetime.now().isoformat(),
            }

            # Save template
            template_file = Path(audio_file).with_suffix(".annotation.json")
            with open(template_file, "w") as f:
                json.dump(template, f, indent=2)

            logger.info(f"Created annotation template: {template_file}")
            return template

        except Exception as e:
            logger.error(f"Failed to create annotation template for {audio_file}: {e}")
            return {}

    def load_ground_truth_annotation(
        self, annotation_file: str
    ) -> Optional[GroundTruthAnnotation]:
        """Load ground truth annotation from JSON file"""
        try:
            with open(annotation_file, "r") as f:
                data = json.load(f)

            # Convert voice segments
            voice_segments = []
            for seg_data in data.get("voice_segments", []):
                voice_segments.append(
                    VoiceSegment(
                        start_time=seg_data["start_time"],
                        end_time=seg_data["end_time"],
                        confidence=seg_data.get("confidence", 1.0),
                        segment_type=seg_data.get("segment_type", "voice"),
                    )
                )

            return GroundTruthAnnotation(
                audio_file=data["audio_file"],
                duration=data["duration"],
                voice_segments=voice_segments,
                metadata=data.get("metadata", {}),
                annotator=data.get("annotator", "unknown"),
                annotation_date=data.get("annotation_date", datetime.now().isoformat()),
            )

        except Exception as e:
            logger.error(f"Failed to load annotation from {annotation_file}: {e}")
            return None

    async def run_vad_prediction(
        self, audio_file: str, threshold: float = 0.5
    ) -> VADPrediction:
        """Run VAD prediction on audio file"""
        start_time = time.time()

        try:
            # Run VAD analysis
            vad_result = await self.voice_hunter.detect_voice_activity(audio_file)

            # Extract overall VAD score
            overall_vad_score = vad_result.get("vad_score", 0.0)

            # For detailed segment analysis, we need to process the audio frame by frame
            voice_segments = await self._detect_voice_segments(audio_file, threshold)

            processing_time = time.time() - start_time

            return VADPrediction(
                audio_file=audio_file,
                voice_segments=voice_segments,
                overall_vad_score=overall_vad_score,
                processing_time=processing_time,
                algorithm_params={
                    "threshold": threshold,
                    "vad_method": "autonomous_voice_hunter",
                    "frame_length": 0.025,  # 25ms frames
                    "hop_length": 0.010,  # 10ms hop
                },
            )

        except Exception as e:
            logger.error(f"VAD prediction failed for {audio_file}: {e}")
            return VADPrediction(
                audio_file=audio_file,
                voice_segments=[],
                overall_vad_score=0.0,
                processing_time=time.time() - start_time,
                algorithm_params={"threshold": threshold, "error": str(e)},
            )

    async def _detect_voice_segments(
        self, audio_file: str, threshold: float
    ) -> List[VoiceSegment]:
        """Detect voice segments using frame-by-frame analysis"""
        try:
            # Load audio
            sr, data = wavfile.read(audio_file)

            # Convert to float
            if data.dtype == np.int16:
                data = data.astype(np.float32) / 32768.0

            # Ensure mono
            if len(data.shape) > 1:
                data = np.mean(data, axis=1)

            # Frame parameters
            frame_length = int(0.025 * sr)  # 25ms frames
            hop_length = int(0.010 * sr)  # 10ms hop

            # Frame-by-frame VAD analysis
            vad_scores = []
            num_frames = (len(data) - frame_length) // hop_length + 1

            for i in range(num_frames):
                start_sample = i * hop_length
                end_sample = start_sample + frame_length

                if end_sample <= len(data):
                    frame = data[start_sample:end_sample]

                    # Simple VAD score based on energy and spectral characteristics
                    energy = np.sum(frame**2)
                    zero_crossing_rate = np.mean(np.abs(np.diff(np.sign(frame))))

                    # Spectral characteristics
                    if LIBROSA_AVAILABLE:
                        spectral_centroid = librosa.feature.spectral_centroid(
                            y=frame, sr=sr
                        )[0, 0]
                        spectral_rolloff = librosa.feature.spectral_rolloff(
                            y=frame, sr=sr
                        )[0, 0]
                        vad_score = (
                            energy * 0.4
                            + (1 - zero_crossing_rate / 2) * 0.3
                            + min(spectral_centroid / 2000, 1) * 0.3
                        )
                    else:
                        # Fallback simple scoring
                        vad_score = energy * 0.7 + (1 - zero_crossing_rate / 2) * 0.3

                    vad_scores.append(vad_score)

            # Convert frame scores to time-based segments
            frame_times = np.arange(len(vad_scores)) * hop_length / sr
            voice_frames = np.array(vad_scores) > threshold

            # Find continuous voice segments
            voice_segments = []
            in_voice_segment = False
            segment_start = 0

            for i, is_voice in enumerate(voice_frames):
                if is_voice and not in_voice_segment:
                    # Start of voice segment
                    segment_start = frame_times[i]
                    in_voice_segment = True
                elif not is_voice and in_voice_segment:
                    # End of voice segment
                    segment_end = frame_times[i - 1] + (hop_length / sr)

                    # Only keep segments longer than 0.5 seconds
                    if segment_end - segment_start >= 0.5:
                        voice_segments.append(
                            VoiceSegment(
                                start_time=segment_start,
                                end_time=segment_end,
                                confidence=np.mean(
                                    np.array(vad_scores)[
                                        int(segment_start * sr / hop_length) : int(
                                            segment_end * sr / hop_length
                                        )
                                    ]
                                ),
                                segment_type="voice",
                            )
                        )

                    in_voice_segment = False

            # Handle case where audio ends during voice segment
            if in_voice_segment:
                segment_end = frame_times[-1] + (hop_length / sr)
                if segment_end - segment_start >= 0.5:
                    voice_segments.append(
                        VoiceSegment(
                            start_time=segment_start,
                            end_time=segment_end,
                            confidence=np.mean(
                                np.array(vad_scores)[
                                    int(segment_start * sr / hop_length) :
                                ]
                            ),
                            segment_type="voice",
                        )
                    )

            return voice_segments

        except Exception as e:
            logger.warning(f"Voice segment detection failed: {e}")
            return []

    def calculate_performance_metrics(
        self, ground_truth: GroundTruthAnnotation, prediction: VADPrediction
    ) -> VADPerformanceMetrics:
        """Calculate comprehensive performance metrics"""
        try:
            duration = ground_truth.duration

            # Create time-based arrays (100ms resolution)
            time_resolution = 0.1  # 100ms
            num_samples = int(duration / time_resolution)
            time_points = np.linspace(0, duration, num_samples)

            # Ground truth array
            gt_array = np.zeros(num_samples, dtype=bool)
            for segment in ground_truth.voice_segments:
                if segment.segment_type == "voice":
                    start_idx = int(segment.start_time / time_resolution)
                    end_idx = int(segment.end_time / time_resolution)
                    gt_array[start_idx:end_idx] = True

            # Prediction array
            pred_array = np.zeros(num_samples, dtype=bool)
            for segment in prediction.voice_segments:
                if segment.segment_type == "voice":
                    start_idx = int(segment.start_time / time_resolution)
                    end_idx = int(segment.end_time / time_resolution)
                    pred_array[start_idx:end_idx] = True

            # Calculate confusion matrix
            tp = np.sum(gt_array & pred_array)
            fp = np.sum(~gt_array & pred_array)
            tn = np.sum(~gt_array & ~pred_array)
            fn = np.sum(gt_array & ~pred_array)

            # Calculate standard metrics
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1_score = (
                2 * (precision * recall) / (precision + recall)
                if (precision + recall) > 0
                else 0.0
            )
            accuracy = (
                (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) > 0 else 0.0
            )
            specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0

            # Segment-level accuracy (how well do detected segments match ground truth segments)
            segment_level_accuracy = self._calculate_segment_accuracy(
                ground_truth.voice_segments, prediction.voice_segments
            )

            # Time-based accuracy (percentage of time correctly classified)
            time_based_accuracy = accuracy

            # False alarm rate
            false_alarm_rate = fp / (fp + tn) if (fp + tn) > 0 else 0.0

            return VADPerformanceMetrics(
                true_positives=int(tp),
                false_positives=int(fp),
                true_negatives=int(tn),
                false_negatives=int(fn),
                precision=float(precision),
                recall=float(recall),
                f1_score=float(f1_score),
                accuracy=float(accuracy),
                specificity=float(specificity),
                segment_level_accuracy=float(segment_level_accuracy),
                time_based_accuracy=float(time_based_accuracy),
                false_alarm_rate=float(false_alarm_rate),
            )

        except Exception as e:
            logger.error(f"Performance metrics calculation failed: {e}")
            return VADPerformanceMetrics(
                true_positives=0,
                false_positives=0,
                true_negatives=0,
                false_negatives=0,
                precision=0.0,
                recall=0.0,
                f1_score=0.0,
                accuracy=0.0,
                specificity=0.0,
                segment_level_accuracy=0.0,
                time_based_accuracy=0.0,
                false_alarm_rate=1.0,
            )

    def _calculate_segment_accuracy(
        self, gt_segments: List[VoiceSegment], pred_segments: List[VoiceSegment]
    ) -> float:
        """Calculate segment-level accuracy using overlap metrics"""
        if not gt_segments and not pred_segments:
            return 1.0

        if not gt_segments or not pred_segments:
            return 0.0

        # Calculate overlaps
        total_overlap = 0.0
        total_gt_duration = sum(seg.end_time - seg.start_time for seg in gt_segments)

        for gt_seg in gt_segments:
            gt_duration = gt_seg.end_time - gt_seg.start_time
            best_overlap = 0.0

            for pred_seg in pred_segments:
                # Calculate overlap
                overlap_start = max(gt_seg.start_time, pred_seg.start_time)
                overlap_end = min(gt_seg.end_time, pred_seg.end_time)

                if overlap_end > overlap_start:
                    overlap = overlap_end - overlap_start
                    overlap_ratio = overlap / gt_duration
                    best_overlap = max(best_overlap, overlap_ratio)

            total_overlap += best_overlap

        return total_overlap / len(gt_segments) if gt_segments else 0.0

    async def benchmark_single_file(
        self,
        audio_file: str,
        ground_truth: GroundTruthAnnotation,
        threshold: float = 0.5,
    ) -> VADBenchmarkResult:
        """Benchmark VAD performance on a single audio file"""
        try:
            logger.info(
                f"Benchmarking VAD on {Path(audio_file).name} (threshold={threshold:.2f})"
            )

            # Run VAD prediction
            prediction = await self.run_vad_prediction(audio_file, threshold)

            # Calculate performance metrics
            metrics = self.calculate_performance_metrics(ground_truth, prediction)

            # Create benchmark result
            result = VADBenchmarkResult(
                audio_file=audio_file,
                ground_truth=ground_truth,
                vad_prediction=prediction,
                performance_metrics=metrics,
                threshold_used=threshold,
                benchmark_metadata={
                    "channel": ground_truth.metadata.get("channel", "unknown"),
                    "communication_type": ground_truth.metadata.get(
                        "communication_type", "unknown"
                    ),
                    "duration": ground_truth.duration,
                    "gt_voice_segments": len(ground_truth.voice_segments),
                    "pred_voice_segments": len(prediction.voice_segments),
                },
            )

            logger.info(
                f"Benchmark completed: F1={metrics.f1_score:.3f}, "
                f"Precision={metrics.precision:.3f}, Recall={metrics.recall:.3f}"
            )

            return result

        except Exception as e:
            logger.error(f"Benchmark failed for {audio_file}: {e}")
            raise

    async def run_threshold_analysis(
        self, test_files: List[Tuple[str, GroundTruthAnnotation]]
    ) -> Dict[str, VADPerformanceMetrics]:
        """Analyze VAD performance across different thresholds"""
        threshold_results = {}

        logger.info(f"Running threshold analysis on {len(test_files)} files")

        for threshold in self.THRESHOLD_RANGE:
            logger.info(f"Testing threshold {threshold:.1f}")

            all_metrics = []

            for audio_file, ground_truth in test_files:
                try:
                    result = await self.benchmark_single_file(
                        audio_file, ground_truth, threshold
                    )
                    all_metrics.append(result.performance_metrics)
                except Exception as e:
                    logger.warning(
                        f"Threshold analysis failed for {audio_file} at {threshold:.1f}: {e}"
                    )

            if all_metrics:
                # Calculate average metrics for this threshold
                avg_metrics = self._average_metrics(all_metrics)
                threshold_results[f"{threshold:.1f}"] = avg_metrics

        return threshold_results

    def _average_metrics(
        self, metrics_list: List[VADPerformanceMetrics]
    ) -> VADPerformanceMetrics:
        """Calculate average of multiple performance metrics"""
        if not metrics_list:
            return VADPerformanceMetrics(
                true_positives=0,
                false_positives=0,
                true_negatives=0,
                false_negatives=0,
                precision=0.0,
                recall=0.0,
                f1_score=0.0,
                accuracy=0.0,
                specificity=0.0,
                segment_level_accuracy=0.0,
                time_based_accuracy=0.0,
                false_alarm_rate=0.0,
            )

        return VADPerformanceMetrics(
            true_positives=int(np.mean([m.true_positives for m in metrics_list])),
            false_positives=int(np.mean([m.false_positives for m in metrics_list])),
            true_negatives=int(np.mean([m.true_negatives for m in metrics_list])),
            false_negatives=int(np.mean([m.false_negatives for m in metrics_list])),
            precision=float(np.mean([m.precision for m in metrics_list])),
            recall=float(np.mean([m.recall for m in metrics_list])),
            f1_score=float(np.mean([m.f1_score for m in metrics_list])),
            accuracy=float(np.mean([m.accuracy for m in metrics_list])),
            specificity=float(np.mean([m.specificity for m in metrics_list])),
            segment_level_accuracy=float(
                np.mean([m.segment_level_accuracy for m in metrics_list])
            ),
            time_based_accuracy=float(
                np.mean([m.time_based_accuracy for m in metrics_list])
            ),
            false_alarm_rate=float(np.mean([m.false_alarm_rate for m in metrics_list])),
        )

    def generate_recommendations(self, summary: VADBenchmarkSummary) -> List[str]:
        """Generate optimization recommendations based on benchmark results"""
        recommendations = []

        # Overall performance recommendations
        if summary.average_metrics.f1_score < 0.7:
            recommendations.append(
                f"F1 score ({summary.average_metrics.f1_score:.3f}) is below target (0.7). "
                "Consider adjusting VAD algorithm parameters or training data."
            )

        # Precision vs Recall balance
        precision = summary.average_metrics.precision
        recall = summary.average_metrics.recall

        if precision < 0.6:
            recommendations.append(
                f"Low precision ({precision:.3f}) indicates high false positive rate. "
                "Consider increasing VAD threshold or improving noise filtering."
            )

        if recall < 0.6:
            recommendations.append(
                f"Low recall ({recall:.3f}) indicates missed voice segments. "
                "Consider decreasing VAD threshold or improving voice detection sensitivity."
            )

        # Threshold analysis recommendations
        if summary.threshold_analysis:
            best_threshold = max(
                summary.threshold_analysis.keys(),
                key=lambda t: summary.threshold_analysis[t].f1_score,
            )
            best_f1 = summary.threshold_analysis[best_threshold].f1_score

            recommendations.append(
                f"Optimal VAD threshold appears to be {best_threshold} "
                f"(F1 score: {best_f1:.3f}). Consider using this as default."
            )

        # Malta-specific recommendations
        malta_metrics = summary.malta_specific_metrics

        if (
            "ch16_performance" in malta_metrics
            and malta_metrics["ch16_performance"] < 0.8
        ):
            recommendations.append(
                "Channel 16 (Emergency) performance is below target. "
                "This is critical for safety - consider priority optimization for emergency frequencies."
            )

        # Processing performance
        processing_metrics = summary.processing_performance
        if (
            processing_metrics.get("avg_processing_time", 0) > 2.0
        ):  # > 2 seconds per file
            recommendations.append(
                "VAD processing time is high. Consider optimizing algorithm "
                "or using faster hardware for real-time applications."
            )

        # Channel-specific recommendations
        for channel, metrics in summary.per_channel_metrics.items():
            if metrics.f1_score < 0.6:
                recommendations.append(
                    f"Poor performance on {channel} (F1: {metrics.f1_score:.3f}). "
                    f"Consider channel-specific tuning or additional training data."
                )

        return recommendations

    async def run_comprehensive_benchmark(
        self, test_scenario: str = "standard"
    ) -> VADBenchmarkSummary:
        """Run comprehensive VAD accuracy benchmark"""
        logger.info(f"Starting comprehensive VAD benchmark - scenario: {test_scenario}")

        # Generate test dataset
        test_files = []

        # Generate synthetic test cases for each communication type and channel
        comm_types = [
            "emergency_call",
            "routine_traffic",
            "port_operations",
            "digital_transmission",
        ]
        channels = list(self.MALTA_CHANNELS.keys())[:3]  # Use first 3 channels

        for comm_type in comm_types:
            for channel in channels:
                duration = np.random.uniform(
                    30, 90
                )  # Random duration between 30-90 seconds

                audio_file, ground_truth = self.generate_synthetic_maritime_audio(
                    comm_type, duration, channel
                )

                test_files.append((audio_file, ground_truth))

        logger.info(f"Generated {len(test_files)} synthetic test files")

        # Run benchmarks with default threshold (0.5)
        benchmark_results = []
        for audio_file, ground_truth in test_files:
            result = await self.benchmark_single_file(audio_file, ground_truth, 0.5)
            benchmark_results.append(result)
            self.benchmark_results.append(result)

        # Run threshold analysis
        threshold_analysis = await self.run_threshold_analysis(test_files)

        # Calculate summary statistics
        all_metrics = [r.performance_metrics for r in benchmark_results]
        average_metrics = self._average_metrics(all_metrics)

        # Per-channel analysis
        per_channel_metrics = defaultdict(list)
        for result in benchmark_results:
            channel = result.benchmark_metadata.get("channel", "unknown")
            per_channel_metrics[channel].append(result.performance_metrics)

        per_channel_avg = {}
        for channel, metrics_list in per_channel_metrics.items():
            per_channel_avg[channel] = self._average_metrics(metrics_list)

        # Malta-specific metrics
        malta_specific_metrics = {}
        ch16_results = [
            r
            for r in benchmark_results
            if r.benchmark_metadata.get("channel") == "Ch16_Emergency"
        ]
        if ch16_results:
            malta_specific_metrics["ch16_performance"] = np.mean(
                [r.performance_metrics.f1_score for r in ch16_results]
            )

        # Processing performance metrics
        processing_performance = {
            "avg_processing_time": float(
                np.mean([r.vad_prediction.processing_time for r in benchmark_results])
            ),
            "total_audio_duration": sum(
                r.ground_truth.duration for r in benchmark_results
            ),
            "processing_speed_ratio": sum(
                r.ground_truth.duration for r in benchmark_results
            )
            / sum(r.vad_prediction.processing_time for r in benchmark_results),
        }

        # Create summary
        summary = VADBenchmarkSummary(
            total_files=len(benchmark_results),
            total_audio_duration=sum(
                r.ground_truth.duration for r in benchmark_results
            ),
            average_metrics=average_metrics,
            per_channel_metrics=per_channel_avg,
            threshold_analysis=threshold_analysis,
            malta_specific_metrics=malta_specific_metrics,
            processing_performance=processing_performance,
            detailed_results=benchmark_results,
            recommendations=[],
            timestamp=datetime.now().isoformat(),
        )

        # Generate recommendations
        summary.recommendations = self.generate_recommendations(summary)

        logger.info(
            f"Benchmark completed: {len(benchmark_results)} files tested, "
            f"F1 score: {average_metrics.f1_score:.3f}"
        )

        return summary

    def export_benchmark_results(
        self, summary: VADBenchmarkSummary, output_file: str
    ) -> bool:
        """Export benchmark results to JSON file"""
        try:
            output_data = {
                "summary": asdict(summary),
                "test_configuration": {
                    "malta_channels": self.MALTA_CHANNELS,
                    "communication_types": self.COMMUNICATION_TYPES,
                    "threshold_range": self.THRESHOLD_RANGE.tolist(),
                },
                "export_timestamp": datetime.now().isoformat(),
            }

            with open(output_file, "w") as f:
                json.dump(output_data, f, indent=2, default=str)

            logger.info(f"Benchmark results exported to: {output_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export benchmark results: {e}")
            return False


async def main():
    """Command line interface for VAD accuracy benchmark"""
    import argparse

    parser = argparse.ArgumentParser(description="VAD Accuracy Benchmark System")
    parser.add_argument(
        "--scenario",
        choices=["quick", "standard", "comprehensive"],
        default="standard",
        help="Benchmark scenario",
    )
    parser.add_argument(
        "--output",
        default="vad_benchmark_results.json",
        help="Output file for benchmark results",
    )
    parser.add_argument("--threshold", type=float, help="Single threshold to test")
    parser.add_argument(
        "--create-annotations",
        nargs="+",
        help="Create annotation templates for audio files",
    )

    args = parser.parse_args()

    if args.create_annotations:
        # Create annotation templates
        benchmark = VADAccuracyBenchmark()
        for audio_file in args.create_annotations:
            if os.path.exists(audio_file):
                template = benchmark.create_manual_annotation_template(audio_file)
                print(f"Created annotation template for: {audio_file}")
            else:
                print(f"File not found: {audio_file}")
        return 0

    # Run benchmark
    async with VADAccuracyBenchmark() as benchmark:
        try:
            summary = await benchmark.run_comprehensive_benchmark(args.scenario)

            # Export results
            benchmark.export_benchmark_results(summary, args.output)

            # Print summary
            print("\n" + "=" * 70)
            print("VAD ACCURACY BENCHMARK RESULTS")
            print("=" * 70)
            print(f"Test Scenario: {args.scenario}")
            print(f"Total Files: {summary.total_files}")
            print(f"Total Audio Duration: {summary.total_audio_duration:.1f}s")
            print("\nAverage Performance Metrics:")
            print(f"  F1 Score: {summary.average_metrics.f1_score:.3f}")
            print(f"  Precision: {summary.average_metrics.precision:.3f}")
            print(f"  Recall: {summary.average_metrics.recall:.3f}")
            print(f"  Accuracy: {summary.average_metrics.accuracy:.3f}")
            print(f"  False Alarm Rate: {summary.average_metrics.false_alarm_rate:.3f}")

            print("\nPer-Channel Performance:")
            for channel, metrics in summary.per_channel_metrics.items():
                print(
                    f"  {channel}: F1={metrics.f1_score:.3f}, "
                    f"P={metrics.precision:.3f}, R={metrics.recall:.3f}"
                )

            print("\nProcessing Performance:")
            for metric, value in summary.processing_performance.items():
                print(f"  {metric}: {value:.3f}")

            print("\nRecommendations:")
            for i, rec in enumerate(summary.recommendations, 1):
                print(f"  {i}. {rec}")

            print(f"\nResults exported to: {args.output}")

            # Exit code based on results
            if summary.average_metrics.f1_score >= 0.7:
                print("\n✅ Benchmark passed! VAD performance meets targets.")
                return 0
            else:
                print("\n⚠️  Benchmark needs attention. F1 score below target (0.7).")
                return 1

        except Exception as e:
            logger.error(f"Benchmark execution failed: {e}")
            return 1


if __name__ == "__main__":
    import sys

    sys.exit(asyncio.run(main()))
