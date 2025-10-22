#!/usr/bin/env python3
"""
Voice Processing Test Orchestrator

Master test orchestration system that coordinates all voice processing and audio
enhancement testing phases. Provides unified test execution, comprehensive reporting,
and Malta-specific maritime operation validation.

References:
- real_autonomous_voice_hunter_test.py: Existing test infrastructure
- run_maritime_validation.sh: Current validation workflow
"""

import asyncio
import json
import logging
import os
import shutil
import sys
import tempfile
import time
import traceback
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from audio_quality_enhancement_validator import (
    AudioQualityEnhancementValidator)
from test_elevenlabs_maritime_integration import (
    ElevenLabsMaritimeIntegrationTest)
# Import test modules
from test_vad_pipeline_integration import (VADPipelineIntegrationTest)
from tests.utils.elevenlabs_mock import (MockApiConfiguration,
                                         mock_elevenlabs_api)
from vad_accuracy_benchmark import VADAccuracyBenchmark

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class TestPhase(Enum):
    """Test execution phases"""

    HARDWARE_VALIDATION = "hardware_validation"
    VAD_PIPELINE = "vad_pipeline"
    ELEVENLABS_INTEGRATION = "elevenlabs_integration"
    VAD_ACCURACY_BENCHMARK = "vad_accuracy_benchmark"
    AUDIO_QUALITY_VALIDATION = "audio_quality_validation"
    PERFORMANCE_ANALYSIS = "performance_analysis"
    REPORT_GENERATION = "report_generation"


@dataclass
class TestPhaseResult:
    """Result of a single test phase"""

    phase: TestPhase
    success: bool
    duration: float
    summary_data: Optional[Dict[str, Any]]
    error_message: Optional[str]
    warnings: List[str]
    recommendations: List[str]


@dataclass
class OrchestrationConfiguration:
    """Configuration for test orchestration"""

    # Test scenario
    test_scenario: str = "standard"  # quick, standard, comprehensive

    # Phase enablement
    enable_hardware_tests: bool = True
    enable_vad_pipeline_tests: bool = True
    enable_elevenlabs_tests: bool = True
    enable_accuracy_benchmarks: bool = True
    enable_quality_validation: bool = True

    # Mock configuration
    use_elevenlabs_mock: bool = False
    mock_failure_rate: float = 0.1
    mock_cache_rate: float = 0.3

    # Test parameters
    capture_duration: int = 30  # seconds
    max_test_duration: int = 3600  # 1 hour maximum
    parallel_execution: bool = True

    # Malta-specific settings
    malta_channels_only: bool = True
    priority_channels: List[str] = None

    # Output configuration
    generate_detailed_reports: bool = True
    export_raw_data: bool = False
    cleanup_temp_files: bool = True

    def __post_init__(self):
        """Set default values for complex fields"""
        if self.priority_channels is None:
            self.priority_channels = [
                "Ch16_Emergency",
                "Ch09_Calling",
                "Ch13_Navigation",
            ]


@dataclass
class ComprehensiveTestResults:
    """Complete test orchestration results"""

    configuration: OrchestrationConfiguration
    execution_summary: Dict[str, Any]
    phase_results: Dict[TestPhase, TestPhaseResult]
    overall_success: bool
    total_duration: float
    malta_specific_metrics: Dict[str, float]
    performance_benchmarks: Dict[str, float]
    quality_improvements: Dict[str, float]
    system_recommendations: List[str]
    detailed_results: Dict[str, Any]
    export_files: List[str]
    timestamp: str


class VoiceProcessingTestOrchestrator:
    """Master orchestrator for voice processing and audio enhancement testing"""

    # Test scenario configurations
    SCENARIO_CONFIGS = {
        "quick": {
            "capture_duration": 10,
            "max_channels": 2,
            "enable_accuracy_benchmarks": False,
            "timeout": 300,  # 5 minutes
        },
        "standard": {
            "capture_duration": 30,
            "max_channels": 3,
            "enable_accuracy_benchmarks": True,
            "timeout": 1800,  # 30 minutes
        },
        "comprehensive": {
            "capture_duration": 60,
            "max_channels": 5,
            "enable_accuracy_benchmarks": True,
            "timeout": 3600,  # 1 hour
        },
    }

    def __init__(self, config: Optional[OrchestrationConfiguration] = None):
        """Initialize voice processing test orchestrator"""
        self.config = config or OrchestrationConfiguration()

        # Apply scenario-specific configurations
        scenario_config = self.SCENARIO_CONFIGS.get(self.config.test_scenario, {})
        if scenario_config:
            for key, value in scenario_config.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)

        # Test state
        self.phase_results = {}
        self.temp_dir = Path(tempfile.mkdtemp(prefix="voice_processing_orchestrator_"))
        self.start_time = None
        self.test_files = []

        # Initialize test components
        self.vad_pipeline_test = None
        self.elevenlabs_test = None
        self.vad_benchmark = None
        self.quality_validator = None

        logger.info("Voice Processing Test Orchestrator initialized")
        logger.info(f"Test scenario: {self.config.test_scenario}")
        logger.info(f"Temporary directory: {self.temp_dir}")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()

    def cleanup(self):
        """Clean up temporary files and resources"""
        if self.config.cleanup_temp_files:
            try:
                if self.temp_dir.exists():
                    shutil.rmtree(self.temp_dir)
                    logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
            except Exception as e:
                logger.warning(f"Error during cleanup: {e}")

        # Clean up test components
        for component in [
            self.vad_pipeline_test,
            self.elevenlabs_test,
            self.vad_benchmark,
        ]:
            if component and hasattr(component, "cleanup"):
                try:
                    component.cleanup()
                except Exception as e:
                    logger.warning(f"Error cleaning up test component: {e}")

    async def execute_hardware_validation_phase(self) -> TestPhaseResult:
        """Execute hardware validation phase"""
        phase_start = time.time()

        try:
            logger.info("Starting hardware validation phase")

            # Test SDRplay hardware availability
            hardware_results = {
                "sdrplay_available": False,
                "sdrplay_version": None,
                "frequencies_tested": [],
                "signal_quality": {},
            }

            try:
                # Import and test maritime capture
                from maritime_aviation_capture import MaritimeAviationCapture

                maritime_capture = MaritimeAviationCapture()
                hardware_available = await maritime_capture.validate_hardware()
                hardware_results["sdrplay_available"] = hardware_available

                if hardware_available:
                    # Test key Malta frequencies
                    test_frequencies = [156.800, 156.450, 156.650]  # Ch16, Ch09, Ch13

                    for freq in test_frequencies:
                        try:
                            await maritime_capture.set_frequency(freq)
                            # Short test capture
                            test_data = await maritime_capture.capture_audio(duration=5)

                            if test_data is not None:
                                # Basic signal quality assessment
                                signal_power = np.mean(test_data**2)
                                noise_floor = np.percentile(np.abs(test_data), 10)
                                snr_estimate = 10 * np.log10(
                                    signal_power / (noise_floor**2 + 1e-10)
                                )

                                hardware_results["frequencies_tested"].append(freq)
                                hardware_results["signal_quality"][f"{freq:.1f}MHz"] = {
                                    "signal_power_db": float(
                                        10 * np.log10(signal_power + 1e-10)
                                    ),
                                    "estimated_snr_db": float(snr_estimate),
                                    "test_success": True,
                                }

                            await asyncio.sleep(1)  # Brief pause between frequencies

                        except Exception as e:
                            logger.warning(f"Frequency test failed for {freq}MHz: {e}")
                            hardware_results["signal_quality"][f"{freq:.1f}MHz"] = {
                                "test_success": False,
                                "error": str(e),
                            }

            except ImportError as e:
                logger.warning(f"Maritime capture not available: {e}")
            except Exception as e:
                logger.warning(f"Hardware validation failed: {e}")

            # Determine phase success
            phase_success = True
            warnings = []
            recommendations = []

            if not hardware_results["sdrplay_available"]:
                warnings.append(
                    "SDRplay hardware not available - tests will use synthetic data"
                )
                recommendations.append(
                    "Install SDRplay drivers and connect hardware for full RF testing"
                )
                # Don't fail the phase - we can use synthetic data
            else:
                if len(hardware_results["frequencies_tested"]) < 2:
                    warnings.append(
                        "Limited frequency testing - check antenna and signal environment"
                    )

                # Check signal quality
                for freq, quality in hardware_results["signal_quality"].items():
                    if (
                        quality.get("test_success")
                        and quality.get("estimated_snr_db", -999) < 10
                    ):
                        warnings.append(
                            f"Low signal quality on {freq} - check antenna positioning"
                        )

            return TestPhaseResult(
                phase=TestPhase.HARDWARE_VALIDATION,
                success=phase_success,
                duration=time.time() - phase_start,
                summary_data=hardware_results,
                error_message=None,
                warnings=warnings,
                recommendations=recommendations,
            )

        except Exception as e:
            logger.error(f"Hardware validation phase failed: {e}")
            return TestPhaseResult(
                phase=TestPhase.HARDWARE_VALIDATION,
                success=False,
                duration=time.time() - phase_start,
                summary_data={},
                error_message=str(e),
                warnings=[],
                recommendations=["Check hardware connections and driver installation"],
            )

    async def execute_vad_pipeline_phase(self) -> TestPhaseResult:
        """Execute VAD pipeline integration test phase"""
        phase_start = time.time()

        try:
            logger.info("Starting VAD pipeline integration test phase")

            # Configure VAD pipeline test
            vad_config = {
                "capture_duration": self.config.capture_duration,
                "enable_elevenlabs": self.config.enable_elevenlabs_tests
                and not self.config.use_elevenlabs_mock,
            }

            # Use hardware if available from previous phase
            hardware_available = False
            if TestPhase.HARDWARE_VALIDATION in self.phase_results:
                hw_result = self.phase_results[TestPhase.HARDWARE_VALIDATION]
                hardware_available = hw_result.summary_data.get(
                    "sdrplay_available", False
                )

            async with VADPipelineIntegrationTest(vad_config) as vad_test:
                self.vad_pipeline_test = vad_test

                # Run comprehensive test
                vad_summary = await vad_test.run_comprehensive_test(
                    self.config.test_scenario
                )

                # Export detailed results
                vad_results_file = self.temp_dir / "vad_pipeline_results.json"
                vad_test.export_results(str(vad_results_file))
                self.test_files.append(str(vad_results_file))

                # Evaluate success
                success_criteria = {
                    "min_success_rate": 0.8,
                    "min_vad_improvement": 0.05,
                    "max_processing_time": 120,  # 2 minutes per test
                }

                success_rate = vad_summary.successful_tests / max(
                    vad_summary.total_tests, 1
                )
                phase_success = (
                    success_rate >= success_criteria["min_success_rate"]
                    and vad_summary.average_vad_improvement
                    >= success_criteria["min_vad_improvement"]
                    and vad_summary.average_processing_time
                    <= success_criteria["max_processing_time"]
                )

                warnings = []
                recommendations = []

                if success_rate < success_criteria["min_success_rate"]:
                    warnings.append(
                        f"VAD pipeline success rate ({success_rate:.1%}) below target"
                    )
                    recommendations.append(
                        "Review VAD algorithm parameters and input audio quality"
                    )

                if (
                    vad_summary.average_vad_improvement
                    < success_criteria["min_vad_improvement"]
                ):
                    warnings.append(
                        "Limited VAD improvement - check ElevenLabs integration"
                    )

                if not hardware_available:
                    warnings.append(
                        "Tests performed with synthetic audio - real RF testing recommended"
                    )

                return TestPhaseResult(
                    phase=TestPhase.VAD_PIPELINE,
                    success=phase_success,
                    duration=time.time() - phase_start,
                    summary_data=asdict(vad_summary),
                    error_message=None,
                    warnings=warnings,
                    recommendations=recommendations,
                )

        except Exception as e:
            logger.error(f"VAD pipeline phase failed: {e}")
            return TestPhaseResult(
                phase=TestPhase.VAD_PIPELINE,
                success=False,
                duration=time.time() - phase_start,
                summary_data={},
                error_message=str(e),
                warnings=[],
                recommendations=["Check VAD algorithm implementation and dependencies"],
            )

    async def execute_elevenlabs_integration_phase(self) -> TestPhaseResult:
        """Execute ElevenLabs integration test phase"""
        phase_start = time.time()

        try:
            logger.info("Starting ElevenLabs integration test phase")

            # Configure ElevenLabs test
            api_key = (
                os.environ.get("ELEVENLABS_API_KEY")
                if not self.config.use_elevenlabs_mock
                else None
            )

            # Use mock if configured or no API key available
            use_mock = self.config.use_elevenlabs_mock or not api_key

            if use_mock:
                logger.info("Using ElevenLabs mock for testing")
                mock_config = MockApiConfiguration(
                    failure_rate=self.config.mock_failure_rate,
                    cache_hit_rate=self.config.mock_cache_rate,
                    processing_delay_range=(0.1, 1.0),
                )

                async with mock_elevenlabs_api(mock_config) as mock_processor:
                    # Create test with mock
                    async with ElevenLabsMaritimeIntegrationTest(
                        self.config.test_scenario, None
                    ) as el_test:
                        # Override the processor with mock
                        el_test.elevenlabs_processor = mock_processor
                        self.elevenlabs_test = el_test

                        # Run comprehensive test
                        el_summary = await el_test.run_comprehensive_maritime_test()
            else:
                # Use real API
                async with ElevenLabsMaritimeIntegrationTest(
                    self.config.test_scenario, api_key
                ) as el_test:
                    self.elevenlabs_test = el_test

                    # Run comprehensive test
                    el_summary = await el_test.run_comprehensive_maritime_test()

            # Export detailed results
            el_results_file = self.temp_dir / "elevenlabs_integration_results.json"
            self.elevenlabs_test.export_results(str(el_results_file), el_summary)
            self.test_files.append(str(el_results_file))

            # Evaluate success
            success_criteria = {
                "min_success_rate": (
                    0.9 if not use_mock else 0.7
                ),  # Lower threshold for mock
                "min_quality_improvement": 2.0,  # 2dB SNR improvement
                "max_daily_cost": 5.0,  # $5 maximum
            }

            success_rate = el_summary.successful_tests / max(
                el_summary.total_tests_run, 1
            )
            phase_success = (
                success_rate >= success_criteria["min_success_rate"]
                and el_summary.average_quality_improvement
                >= success_criteria["min_quality_improvement"]
                and el_summary.total_api_cost <= success_criteria["max_daily_cost"]
            )

            warnings = []
            recommendations = []

            if use_mock:
                warnings.append(
                    "Tests performed with ElevenLabs mock - real API testing recommended"
                )
            elif not el_summary.elevenlabs_api_available:
                warnings.append(
                    "ElevenLabs API unavailable - check API key and connectivity"
                )
                recommendations.append(
                    "Verify ELEVENLABS_API_KEY environment variable is set"
                )

            if el_summary.total_api_cost > success_criteria["max_daily_cost"] * 0.8:
                warnings.append(
                    f"API costs approaching daily limit (${el_summary.total_api_cost:.2f})"
                )
                recommendations.append(
                    "Consider using DRAFT quality for non-critical processing"
                )

            if success_rate < success_criteria["min_success_rate"]:
                recommendations.append("Review ElevenLabs integration error handling")

            return TestPhaseResult(
                phase=TestPhase.ELEVENLABS_INTEGRATION,
                success=phase_success,
                duration=time.time() - phase_start,
                summary_data=asdict(el_summary),
                error_message=None,
                warnings=warnings,
                recommendations=recommendations,
            )

        except Exception as e:
            logger.error(f"ElevenLabs integration phase failed: {e}")
            return TestPhaseResult(
                phase=TestPhase.ELEVENLABS_INTEGRATION,
                success=False,
                duration=time.time() - phase_start,
                summary_data={},
                error_message=str(e),
                warnings=[],
                recommendations=[
                    "Check ElevenLabs API configuration and network connectivity"
                ],
            )

    async def execute_vad_accuracy_benchmark_phase(self) -> TestPhaseResult:
        """Execute VAD accuracy benchmark phase"""
        phase_start = time.time()

        if not self.config.enable_accuracy_benchmarks:
            logger.info("VAD accuracy benchmarks disabled - skipping phase")
            return TestPhaseResult(
                phase=TestPhase.VAD_ACCURACY_BENCHMARK,
                success=True,
                duration=0.0,
                summary_data={"skipped": True, "reason": "disabled_in_config"},
                error_message=None,
                warnings=["VAD accuracy benchmarks were skipped"],
                recommendations=[],
            )

        try:
            logger.info("Starting VAD accuracy benchmark phase")

            async with VADAccuracyBenchmark() as vad_benchmark:
                self.vad_benchmark = vad_benchmark

                # Run comprehensive benchmark
                benchmark_summary = await vad_benchmark.run_comprehensive_benchmark(
                    self.config.test_scenario
                )

                # Export detailed results
                benchmark_results_file = (
                    self.temp_dir / "vad_accuracy_benchmark_results.json"
                )
                vad_benchmark.export_benchmark_results(
                    benchmark_summary, str(benchmark_results_file)
                )
                self.test_files.append(str(benchmark_results_file))

                # Evaluate success
                success_criteria = {
                    "min_f1_score": 0.7,
                    "min_precision": 0.6,
                    "min_recall": 0.6,
                    "max_false_alarm_rate": 0.2,
                }

                metrics = benchmark_summary.average_metrics
                phase_success = (
                    metrics.f1_score >= success_criteria["min_f1_score"]
                    and metrics.precision >= success_criteria["min_precision"]
                    and metrics.recall >= success_criteria["min_recall"]
                    and metrics.false_alarm_rate
                    <= success_criteria["max_false_alarm_rate"]
                )

                warnings = []
                recommendations = []

                if metrics.f1_score < success_criteria["min_f1_score"]:
                    warnings.append(f"F1 score ({metrics.f1_score:.3f}) below target")
                    recommendations.extend(benchmark_summary.recommendations)

                if metrics.precision < 0.5 or metrics.recall < 0.5:
                    warnings.append("Poor precision or recall balance")
                    recommendations.append("Consider VAD threshold optimization")

                return TestPhaseResult(
                    phase=TestPhase.VAD_ACCURACY_BENCHMARK,
                    success=phase_success,
                    duration=time.time() - phase_start,
                    summary_data=asdict(benchmark_summary),
                    error_message=None,
                    warnings=warnings,
                    recommendations=recommendations,
                )

        except Exception as e:
            logger.error(f"VAD accuracy benchmark phase failed: {e}")
            return TestPhaseResult(
                phase=TestPhase.VAD_ACCURACY_BENCHMARK,
                success=False,
                duration=time.time() - phase_start,
                summary_data={},
                error_message=str(e),
                warnings=[],
                recommendations=[
                    "Check VAD benchmark implementation and test data generation"
                ],
            )

    async def execute_audio_quality_validation_phase(self) -> TestPhaseResult:
        """Execute audio quality validation phase"""
        phase_start = time.time()

        try:
            logger.info("Starting audio quality validation phase")

            if not self.quality_validator:
                self.quality_validator = AudioQualityEnhancementValidator()

            # Collect audio files from previous phases for quality validation
            test_audio_pairs = []

            # Look for processed audio files from previous phases
            for phase_result in self.phase_results.values():
                if phase_result.summary_data:
                    # Extract audio files from test results
                    summary = phase_result.summary_data

                    if "test_results" in summary:
                        for test_result in summary.get("test_results", []):
                            if isinstance(test_result, dict):
                                input_file = test_result.get(
                                    "input_file"
                                ) or test_result.get("audio_file")
                                processed_file = test_result.get(
                                    "output_file"
                                ) or test_result.get("processed_file")

                                if input_file and os.path.exists(input_file):
                                    test_audio_pairs.append(
                                        (input_file, processed_file)
                                    )

            # If no audio files found, create synthetic test cases
            if not test_audio_pairs:
                logger.info(
                    "No audio files from previous phases - creating synthetic test cases"
                )

                for i in range(3):  # Create 3 synthetic test cases
                    # Create synthetic audio
                    duration = 30
                    sample_rate = 48000
                    t = np.linspace(0, duration, int(sample_rate * duration))

                    # Voice signal with noise
                    voice_signal = (
                        0.6
                        * np.sin(2 * np.pi * 400 * t)
                        * (1 + 0.3 * np.sin(2 * np.pi * 3 * t))
                    )
                    noise = 0.3 * np.random.normal(0, 1, len(t))
                    signal_data = voice_signal + noise

                    # Normalize
                    signal_data = signal_data / np.max(np.abs(signal_data)) * 0.8

                    # Save original
                    import scipy.io.wavfile as wavfile

                    original_file = self.temp_dir / f"synthetic_original_{i+1}.wav"
                    wavfile.write(
                        str(original_file),
                        sample_rate,
                        (signal_data * 32767).astype(np.int16),
                    )

                    # Create "processed" version with simple noise reduction
                    from scipy import signal as scipy_signal

                    b, a = scipy_signal.butter(
                        2, 200 / (sample_rate / 2), btype="high"
                    )  # High-pass filter
                    processed_signal = scipy_signal.filtfilt(b, a, signal_data)
                    processed_signal *= 0.9  # Slight gain reduction

                    processed_file = self.temp_dir / f"synthetic_processed_{i+1}.wav"
                    wavfile.write(
                        str(processed_file),
                        sample_rate,
                        (processed_signal * 32767).astype(np.int16),
                    )

                    test_audio_pairs.append((str(original_file), str(processed_file)))

            # Run quality validation on collected files
            validation_results = []
            for original_file, processed_file in test_audio_pairs[
                :10
            ]:  # Limit to 10 files
                try:
                    result = self.quality_validator.validate_enhancement(
                        original_file, processed_file
                    )
                    validation_results.append(result)
                except Exception as e:
                    logger.warning(
                        f"Quality validation failed for {Path(original_file).name}: {e}"
                    )

            # Generate quality report
            if validation_results:
                quality_report_file = (
                    self.temp_dir / "audio_quality_validation_report.json"
                )
                self.quality_validator.generate_quality_report(
                    validation_results, str(quality_report_file)
                )
                self.test_files.append(str(quality_report_file))

                # Calculate summary metrics
                successful_validations = [
                    r for r in validation_results if r.processed_metrics
                ]

                if successful_validations:
                    avg_score = np.mean(
                        [r.overall_score for r in successful_validations]
                    )
                    avg_snr_improvement = np.mean(
                        [
                            r.improvement_metrics.get("snr_improvement_db", 0)
                            for r in successful_validations
                        ]
                    )
                    pass_rate = np.mean(
                        [r.passed_validation for r in successful_validations]
                    )
                else:
                    avg_score = 0.0
                    avg_snr_improvement = 0.0
                    pass_rate = 0.0

                # Evaluate success
                success_criteria = {
                    "min_avg_score": 0.6,
                    "min_snr_improvement": 1.0,  # 1dB minimum
                    "min_pass_rate": 0.7,
                }

                phase_success = (
                    avg_score >= success_criteria["min_avg_score"]
                    and avg_snr_improvement >= success_criteria["min_snr_improvement"]
                    and pass_rate >= success_criteria["min_pass_rate"]
                )

                warnings = []
                recommendations = []

                if avg_score < success_criteria["min_avg_score"]:
                    warnings.append(f"Low average quality score ({avg_score:.3f})")
                    recommendations.append(
                        "Review audio processing pipeline and ElevenLabs settings"
                    )

                if avg_snr_improvement < success_criteria["min_snr_improvement"]:
                    warnings.append(
                        f"Limited SNR improvement ({avg_snr_improvement:.1f}dB)"
                    )
                    recommendations.append("Check noise suppression effectiveness")

                summary_data = {
                    "total_validations": len(validation_results),
                    "successful_validations": len(successful_validations),
                    "average_quality_score": avg_score,
                    "average_snr_improvement": avg_snr_improvement,
                    "validation_pass_rate": pass_rate,
                    "detailed_results": [
                        asdict(r) for r in validation_results[:5]
                    ],  # First 5 for summary
                }

            else:
                phase_success = False
                warnings = ["No audio files available for quality validation"]
                recommendations = ["Ensure previous test phases generate audio files"]
                summary_data = {"no_files_available": True}

            return TestPhaseResult(
                phase=TestPhase.AUDIO_QUALITY_VALIDATION,
                success=phase_success,
                duration=time.time() - phase_start,
                summary_data=summary_data,
                error_message=None,
                warnings=warnings,
                recommendations=recommendations,
            )

        except Exception as e:
            logger.error(f"Audio quality validation phase failed: {e}")
            return TestPhaseResult(
                phase=TestPhase.AUDIO_QUALITY_VALIDATION,
                success=False,
                duration=time.time() - phase_start,
                summary_data={},
                error_message=str(e),
                warnings=[],
                recommendations=["Check audio quality validation implementation"],
            )

    def analyze_performance_metrics(self) -> Dict[str, float]:
        """Analyze performance metrics across all test phases"""
        performance_metrics = {}

        try:
            # Processing time analysis
            total_processing_time = sum(
                result.duration for result in self.phase_results.values()
            )
            performance_metrics["total_test_duration_minutes"] = (
                total_processing_time / 60.0
            )

            # Success rate analysis
            successful_phases = sum(
                1 for result in self.phase_results.values() if result.success
            )
            performance_metrics["phase_success_rate"] = successful_phases / len(
                self.phase_results
            )

            # VAD performance (if available)
            vad_pipeline_result = self.phase_results.get(TestPhase.VAD_PIPELINE)
            if vad_pipeline_result and vad_pipeline_result.summary_data:
                vad_summary = vad_pipeline_result.summary_data
                performance_metrics["vad_average_improvement"] = vad_summary.get(
                    "average_vad_improvement", 0
                )
                performance_metrics["vad_processing_time_ratio"] = (
                    vad_summary.get("average_processing_time", 0) / 30.0
                )  # Normalized to 30s audio

            # ElevenLabs performance (if available)
            el_result = self.phase_results.get(TestPhase.ELEVENLABS_INTEGRATION)
            if el_result and el_result.summary_data:
                el_summary = el_result.summary_data
                performance_metrics["elevenlabs_success_rate"] = el_summary.get(
                    "successful_tests", 0
                ) / max(el_summary.get("total_tests_run", 1), 1)
                performance_metrics["elevenlabs_cost_efficiency"] = min(
                    1.0, 1.0 / (el_summary.get("total_api_cost", 0.01) + 0.01)
                )
                performance_metrics["elevenlabs_quality_improvement"] = el_summary.get(
                    "average_quality_improvement", 0
                )

            # VAD accuracy benchmark (if available)
            benchmark_result = self.phase_results.get(TestPhase.VAD_ACCURACY_BENCHMARK)
            if (
                benchmark_result
                and benchmark_result.summary_data
                and not benchmark_result.summary_data.get("skipped")
            ):
                benchmark_summary = benchmark_result.summary_data
                avg_metrics = benchmark_summary.get("average_metrics", {})
                performance_metrics["vad_f1_score"] = avg_metrics.get("f1_score", 0)
                performance_metrics["vad_precision"] = avg_metrics.get("precision", 0)
                performance_metrics["vad_recall"] = avg_metrics.get("recall", 0)

            # Quality validation metrics (if available)
            quality_result = self.phase_results.get(TestPhase.AUDIO_QUALITY_VALIDATION)
            if (
                quality_result
                and quality_result.summary_data
                and not quality_result.summary_data.get("no_files_available")
            ):
                quality_summary = quality_result.summary_data
                performance_metrics["audio_quality_score"] = quality_summary.get(
                    "average_quality_score", 0
                )
                performance_metrics["audio_snr_improvement"] = quality_summary.get(
                    "average_snr_improvement", 0
                )

        except Exception as e:
            logger.warning(f"Performance metrics analysis failed: {e}")

        return performance_metrics

    def generate_malta_specific_metrics(self) -> Dict[str, float]:
        """Generate Malta-specific operational metrics"""
        malta_metrics = {}

        try:
            # Hardware metrics for Malta location
            hw_result = self.phase_results.get(TestPhase.HARDWARE_VALIDATION)
            if hw_result and hw_result.summary_data:
                hw_summary = hw_result.summary_data

                # Channel 16 (Emergency) performance - critical for Malta operations
                ch16_quality = hw_summary.get("signal_quality", {}).get("156.8MHz", {})
                if ch16_quality.get("test_success"):
                    malta_metrics["ch16_signal_quality"] = ch16_quality.get(
                        "estimated_snr_db", 0
                    )

                # Overall frequency coverage
                tested_freqs = len(hw_summary.get("frequencies_tested", []))
                malta_metrics["frequency_coverage_ratio"] = (
                    tested_freqs / 5
                )  # Target 5 channels

            # ElevenLabs processing effectiveness for Malta maritime audio
            el_result = self.phase_results.get(TestPhase.ELEVENLABS_INTEGRATION)
            if el_result and el_result.summary_data:
                el_summary = el_result.summary_data
                malta_channels = el_summary.get("malta_channel_results", {})

                if "Ch16_Emergency" in malta_channels:
                    ch16_results = malta_channels["Ch16_Emergency"]
                    malta_metrics["ch16_processing_quality"] = ch16_results.get(
                        "quality_score", 0
                    )
                    malta_metrics["ch16_snr_improvement"] = ch16_results.get(
                        "avg_snr_improvement", 0
                    )

                # Average performance across priority Malta channels
                priority_channels = [
                    "Ch16_Emergency",
                    "Ch09_Calling",
                    "Ch13_Navigation",
                ]
                priority_scores = []
                for channel in priority_channels:
                    if channel in malta_channels:
                        priority_scores.append(
                            malta_channels[channel].get("quality_score", 0)
                        )

                if priority_scores:
                    malta_metrics["priority_channels_avg_quality"] = np.mean(
                        priority_scores
                    )

            # Overall system readiness for Malta operations
            phase_success_count = sum(
                1 for r in self.phase_results.values() if r.success
            )
            malta_metrics["malta_operational_readiness"] = phase_success_count / len(
                self.phase_results
            )

            # Cost efficiency for continuous Malta monitoring
            total_cost = 0.0
            if el_result and el_result.summary_data:
                total_cost = el_result.summary_data.get("total_api_cost", 0)

            # Estimate daily operational cost (24/7 monitoring)
            test_duration_hours = (
                sum(r.duration for r in self.phase_results.values()) / 3600
            )
            if test_duration_hours > 0:
                malta_metrics["estimated_daily_cost"] = total_cost * (
                    24 / test_duration_hours
                )

        except Exception as e:
            logger.warning(f"Malta metrics generation failed: {e}")

        return malta_metrics

    def generate_system_recommendations(self) -> List[str]:
        """Generate comprehensive system recommendations"""
        recommendations = []

        try:
            # Collect recommendations from all phases
            phase_recommendations = []
            for result in self.phase_results.values():
                phase_recommendations.extend(result.recommendations)

            # Remove duplicates while preserving order
            seen = set()
            for rec in phase_recommendations:
                if rec not in seen:
                    recommendations.append(rec)
                    seen.add(rec)

            # Add system-level recommendations based on overall results
            failed_phases = [
                phase
                for phase, result in self.phase_results.items()
                if not result.success
            ]

            if failed_phases:
                critical_failures = [
                    p
                    for p in failed_phases
                    if p in [TestPhase.HARDWARE_VALIDATION, TestPhase.VAD_PIPELINE]
                ]
                if critical_failures:
                    recommendations.insert(
                        0,
                        "Critical system components failed - address hardware and core VAD issues first",
                    )

            # Performance-based recommendations
            performance_metrics = self.analyze_performance_metrics()

            if performance_metrics.get("phase_success_rate", 0) < 0.8:
                recommendations.append(
                    "System reliability below target - review error handling and fallback mechanisms"
                )

            if performance_metrics.get("total_test_duration_minutes", 0) > 60:
                recommendations.append(
                    "Test execution time is high - consider parallel processing optimization"
                )

            # Malta-specific recommendations
            malta_metrics = self.generate_malta_specific_metrics()

            if malta_metrics.get("malta_operational_readiness", 0) < 0.9:
                recommendations.append(
                    "System not fully ready for Malta maritime operations - address failed components"
                )

            if malta_metrics.get("estimated_daily_cost", 0) > 10.0:
                recommendations.append(
                    "Estimated daily operational costs are high - optimize ElevenLabs usage"
                )

            # Configuration recommendations
            if self.config.use_elevenlabs_mock:
                recommendations.append(
                    "Tests performed with mocked services - validate with real APIs before production"
                )

        except Exception as e:
            logger.warning(f"System recommendations generation failed: {e}")

        return recommendations

    async def execute_comprehensive_test_suite(self) -> ComprehensiveTestResults:
        """Execute the complete voice processing test suite"""
        self.start_time = time.time()

        try:
            logger.info("Starting comprehensive voice processing test suite")
            logger.info(f"Configuration: {asdict(self.config)}")

            # Define test phases in execution order
            test_phases = [
                (TestPhase.HARDWARE_VALIDATION, self.execute_hardware_validation_phase),
                (TestPhase.VAD_PIPELINE, self.execute_vad_pipeline_phase),
                (
                    TestPhase.ELEVENLABS_INTEGRATION,
                    self.execute_elevenlabs_integration_phase,
                ),
                (
                    TestPhase.VAD_ACCURACY_BENCHMARK,
                    self.execute_vad_accuracy_benchmark_phase,
                ),
                (
                    TestPhase.AUDIO_QUALITY_VALIDATION,
                    self.execute_audio_quality_validation_phase,
                ),
            ]

            # Execute phases sequentially (parallel execution can be added later)
            for phase, executor in test_phases:
                try:
                    logger.info(f"Executing phase: {phase.value}")

                    # Check if phase is enabled
                    phase_enabled = True
                    if (
                        phase == TestPhase.ELEVENLABS_INTEGRATION
                        and not self.config.enable_elevenlabs_tests
                    ):
                        phase_enabled = False
                    elif (
                        phase == TestPhase.VAD_ACCURACY_BENCHMARK
                        and not self.config.enable_accuracy_benchmarks
                    ):
                        phase_enabled = False

                    if not phase_enabled:
                        logger.info(f"Phase {phase.value} disabled - skipping")
                        self.phase_results[phase] = TestPhaseResult(
                            phase=phase,
                            success=True,
                            duration=0.0,
                            summary_data={
                                "skipped": True,
                                "reason": "disabled_in_config",
                            },
                            error_message=None,
                            warnings=["Phase was skipped due to configuration"],
                            recommendations=[],
                        )
                        continue

                    # Execute phase with timeout
                    result = await asyncio.wait_for(
                        executor(), timeout=self.config.max_test_duration
                    )

                    self.phase_results[phase] = result

                    if result.success:
                        logger.info(
                            f"Phase {phase.value} completed successfully ({result.duration:.1f}s)"
                        )
                    else:
                        logger.warning(
                            f"Phase {phase.value} failed: {result.error_message}"
                        )

                    # Brief pause between phases
                    await asyncio.sleep(1)

                except asyncio.TimeoutError:
                    logger.error(f"Phase {phase.value} timed out")
                    self.phase_results[phase] = TestPhaseResult(
                        phase=phase,
                        success=False,
                        duration=self.config.max_test_duration,
                        summary_data={},
                        error_message="Phase execution timed out",
                        warnings=[],
                        recommendations=[
                            f"Optimize {phase.value} execution time or increase timeout"
                        ],
                    )
                except Exception as e:
                    logger.error(f"Phase {phase.value} failed with exception: {e}")
                    self.phase_results[phase] = TestPhaseResult(
                        phase=phase,
                        success=False,
                        duration=0.0,
                        summary_data={},
                        error_message=str(e),
                        warnings=[],
                        recommendations=[f"Debug and fix {phase.value} implementation"],
                    )

            # Analyze results and generate comprehensive report
            total_duration = time.time() - self.start_time
            overall_success = all(
                result.success for result in self.phase_results.values()
            )

            # Generate metrics and recommendations
            performance_benchmarks = self.analyze_performance_metrics()
            malta_specific_metrics = self.generate_malta_specific_metrics()
            system_recommendations = self.generate_system_recommendations()

            # Extract quality improvements
            quality_improvements = {}
            for phase, result in self.phase_results.items():
                if result.summary_data:
                    if phase == TestPhase.VAD_PIPELINE:
                        quality_improvements["vad_improvement"] = (
                            result.summary_data.get("average_vad_improvement", 0)
                        )
                    elif phase == TestPhase.ELEVENLABS_INTEGRATION:
                        quality_improvements["snr_improvement"] = (
                            result.summary_data.get("average_quality_improvement", 0)
                        )
                    elif (
                        phase == TestPhase.AUDIO_QUALITY_VALIDATION
                        and not result.summary_data.get("no_files_available")
                    ):
                        quality_improvements["overall_quality_score"] = (
                            result.summary_data.get("average_quality_score", 0)
                        )

            # Create execution summary
            execution_summary = {
                "test_scenario": self.config.test_scenario,
                "total_duration_minutes": total_duration / 60.0,
                "phases_executed": len(self.phase_results),
                "successful_phases": sum(
                    1 for r in self.phase_results.values() if r.success
                ),
                "failed_phases": sum(
                    1 for r in self.phase_results.values() if not r.success
                ),
                "skipped_phases": sum(
                    1
                    for r in self.phase_results.values()
                    if r.summary_data and r.summary_data.get("skipped")
                ),
                "warnings_count": sum(
                    len(r.warnings) for r in self.phase_results.values()
                ),
                "recommendations_count": len(system_recommendations),
            }

            # Collect detailed results
            detailed_results = {}
            for phase, result in self.phase_results.items():
                detailed_results[phase.value] = asdict(result)

            # Create comprehensive results
            comprehensive_results = ComprehensiveTestResults(
                configuration=self.config,
                execution_summary=execution_summary,
                phase_results=self.phase_results,
                overall_success=overall_success,
                total_duration=total_duration,
                malta_specific_metrics=malta_specific_metrics,
                performance_benchmarks=performance_benchmarks,
                quality_improvements=quality_improvements,
                system_recommendations=system_recommendations,
                detailed_results=detailed_results,
                export_files=self.test_files,
                timestamp=datetime.now().isoformat(),
            )

            logger.info(
                f"Comprehensive test suite completed: "
                f"{'SUCCESS' if overall_success else 'PARTIAL SUCCESS'} "
                f"({total_duration:.1f}s)"
            )

            return comprehensive_results

        except Exception as e:
            logger.error(f"Comprehensive test suite failed: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")

            # Create error results
            total_duration = time.time() - self.start_time if self.start_time else 0

            return ComprehensiveTestResults(
                configuration=self.config,
                execution_summary={
                    "error": str(e),
                    "total_duration_minutes": total_duration / 60.0,
                },
                phase_results=self.phase_results,
                overall_success=False,
                total_duration=total_duration,
                malta_specific_metrics={},
                performance_benchmarks={},
                quality_improvements={},
                system_recommendations=[f"Fix orchestration error: {str(e)}"],
                detailed_results={},
                export_files=[],
                timestamp=datetime.now().isoformat(),
            )

    def export_comprehensive_results(
        self, results: ComprehensiveTestResults, output_file: str
    ) -> bool:
        """Export comprehensive test results to JSON file"""
        try:
            # Convert results to serializable format
            output_data = asdict(results)

            # Convert enum keys to strings
            if "phase_results" in output_data:
                phase_results_serialized = {}
                for phase, result in output_data["phase_results"].items():
                    if hasattr(phase, "value"):
                        phase_results_serialized[phase.value] = result
                    else:
                        phase_results_serialized[str(phase)] = result
                output_data["phase_results"] = phase_results_serialized

            with open(output_file, "w") as f:
                json.dump(output_data, f, indent=2, default=str)

            logger.info(f"Comprehensive test results exported to: {output_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export comprehensive results: {e}")
            return False


async def main():
    """Command line interface for voice processing test orchestrator"""
    import argparse

    parser = argparse.ArgumentParser(description="Voice Processing Test Orchestrator")
    parser.add_argument(
        "--scenario",
        choices=["quick", "standard", "comprehensive"],
        default="standard",
        help="Test scenario to run",
    )
    parser.add_argument(
        "--output",
        default="voice_processing_test_results.json",
        help="Output file for comprehensive results",
    )
    parser.add_argument(
        "--use-mock",
        action="store_true",
        help="Use ElevenLabs mock instead of real API",
    )
    parser.add_argument(
        "--skip-hardware", action="store_true", help="Skip hardware validation tests"
    )
    parser.add_argument(
        "--skip-elevenlabs",
        action="store_true",
        help="Skip ElevenLabs integration tests",
    )
    parser.add_argument(
        "--skip-benchmarks", action="store_true", help="Skip VAD accuracy benchmarks"
    )
    parser.add_argument(
        "--parallel",
        action="store_true",
        help="Enable parallel test execution (where possible)",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    args = parser.parse_args()

    # Configure logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Create orchestration configuration
    config = OrchestrationConfiguration(
        test_scenario=args.scenario,
        use_elevenlabs_mock=args.use_mock,
        enable_hardware_tests=not args.skip_hardware,
        enable_elevenlabs_tests=not args.skip_elevenlabs,
        enable_accuracy_benchmarks=not args.skip_benchmarks,
        parallel_execution=args.parallel,
    )

    # Run comprehensive test suite
    async with VoiceProcessingTestOrchestrator(config) as orchestrator:
        try:
            results = await orchestrator.execute_comprehensive_test_suite()

            # Export results
            orchestrator.export_comprehensive_results(results, args.output)

            # Print executive summary
            print("\n" + "=" * 100)
            print("VOICE PROCESSING TEST ORCHESTRATOR - EXECUTIVE SUMMARY")
            print("=" * 100)

            print(f"Test Scenario: {results.configuration.test_scenario}")
            print(
                f"Overall Result: {'✅ SUCCESS' if results.overall_success else '⚠️  PARTIAL SUCCESS'}"
            )
            print(f"Total Duration: {results.total_duration/60:.1f} minutes")

            print("\nExecution Summary:")
            for key, value in results.execution_summary.items():
                print(f"  {key}: {value}")

            print("\nPhase Results:")
            for phase, result in results.phase_results.items():
                status = "✅ PASS" if result.success else "❌ FAIL"
                duration = f"({result.duration:.1f}s)"
                print(f"  {phase.value}: {status} {duration}")

            print("\nPerformance Benchmarks:")
            for metric, value in results.performance_benchmarks.items():
                print(f"  {metric}: {value:.3f}")

            print("\nMalta-Specific Metrics:")
            for metric, value in results.malta_specific_metrics.items():
                print(f"  {metric}: {value:.3f}")

            print("\nQuality Improvements:")
            for metric, value in results.quality_improvements.items():
                print(f"  {metric}: {value:.3f}")

            if results.system_recommendations:
                print("\nSystem Recommendations:")
                for i, rec in enumerate(results.system_recommendations, 1):
                    print(f"  {i}. {rec}")

            print(f"\nDetailed results exported to: {args.output}")
            print(f"Additional test files: {len(results.export_files)}")

            # Return appropriate exit code
            if results.overall_success:
                print("\n🎉 All tests completed successfully!")
                return 0
            else:
                failed_phases = [
                    p for p, r in results.phase_results.items() if not r.success
                ]
                print(
                    f"\n⚠️  {len(failed_phases)} phases failed. See detailed results for troubleshooting."
                )
                return 1

        except Exception as e:
            logger.error(f"Orchestrator execution failed: {e}")
            print(f"\n❌ Test orchestration failed: {e}")
            return 1


if __name__ == "__main__":
    import sys

    sys.exit(asyncio.run(main()))
