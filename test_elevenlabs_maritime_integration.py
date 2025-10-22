#!/usr/bin/env python3
"""
ElevenLabs Maritime Integration Test Suite

Comprehensive test suite for validating ElevenLabs integration with captured
maritime audio from Malta waters. Tests noise suppression effectiveness,
cost tracking, batch processing, and error handling.

References:
- elevenlabs_integration.py: Core ElevenLabs processing
- maritime_aviation_capture.py: Maritime RF capture system
"""

import asyncio
import json
import logging
import os
import shutil
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import scipy.io.wavfile as wavfile

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from audio_quality_enhancement_validator import \
    AudioQualityEnhancementValidator
from elevenlabs_integration import ElevenLabsProcessor
from maritime_aviation_capture import MaritimeAviationCapture

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class ElevenLabsTestResult:
    """Result of ElevenLabs processing test"""

    test_name: str
    input_file: str
    output_file: Optional[str]
    quality_preset: str
    processing_time: float
    api_cost: float
    file_size_original: int
    file_size_processed: Optional[int]
    snr_improvement: Optional[float]
    success: bool
    error_message: Optional[str]
    cache_hit: bool
    api_response_time: float
    metadata: Dict[str, Any]


@dataclass
class BatchProcessingResult:
    """Result of batch processing test"""

    total_files: int
    successful_processes: int
    failed_processes: int
    total_cost: float
    total_processing_time: float
    average_snr_improvement: float
    cache_hit_rate: float
    individual_results: List[ElevenLabsTestResult]
    cost_efficiency_score: float


@dataclass
class MaritimeIntegrationSummary:
    """Summary of complete maritime integration testing"""

    hardware_test_passed: bool
    elevenlabs_api_available: bool
    total_tests_run: int
    successful_tests: int
    failed_tests: int
    total_api_cost: float
    average_quality_improvement: float
    malta_channel_results: Dict[str, Dict[str, float]]
    performance_benchmarks: Dict[str, float]
    recommendations: List[str]
    timestamp: str


class ElevenLabsMaritimeIntegrationTest:
    """Comprehensive ElevenLabs maritime integration testing"""

    # Malta maritime channels for testing
    MALTA_TEST_CHANNELS = {
        "Ch16_Emergency": {
            "freq": 156.800,
            "priority": "critical",
            "expected_traffic": "emergency",
        },
        "Ch09_Calling": {
            "freq": 156.450,
            "priority": "high",
            "expected_traffic": "general",
        },
        "Ch13_Navigation": {
            "freq": 156.650,
            "priority": "medium",
            "expected_traffic": "navigation",
        },
        "Ch12_Port": {
            "freq": 156.600,
            "priority": "medium",
            "expected_traffic": "port_ops",
        },
        "Ch06_Safety": {
            "freq": 156.300,
            "priority": "high",
            "expected_traffic": "safety",
        },
    }

    # Test configurations for different scenarios
    TEST_CONFIGS = {
        "quick": {
            "capture_duration": 10,
            "quality_presets": ["DRAFT"],
            "test_timeout": 60,
            "channels_to_test": 2,
        },
        "standard": {
            "capture_duration": 30,
            "quality_presets": ["DRAFT", "STANDARD"],
            "test_timeout": 180,
            "channels_to_test": 3,
        },
        "comprehensive": {
            "capture_duration": 60,
            "quality_presets": ["DRAFT", "STANDARD", "HIGH"],
            "test_timeout": 300,
            "channels_to_test": 5,
        },
    }

    # Cost and performance thresholds
    COST_THRESHOLDS = {
        "max_cost_per_minute": 0.10,  # USD per minute of audio
        "batch_discount_threshold": 10,  # Files needed for batch processing
        "cost_efficiency_target": 0.8,  # Target efficiency score
        "max_daily_budget": 10.0,  # Maximum daily spending limit
    }

    def __init__(self, test_scenario: str = "standard", api_key: Optional[str] = None):
        """Initialize ElevenLabs maritime integration test"""
        self.test_scenario = test_scenario
        self.config = self.TEST_CONFIGS[test_scenario]
        self.test_results = []
        self.total_cost_accumulated = 0.0

        # Create temporary directory for test files
        self.temp_dir = Path(tempfile.mkdtemp(prefix="elevenlabs_maritime_test_"))

        # Initialize components
        self.elevenlabs_processor = None
        self.maritime_capture = None
        self.quality_validator = None

        # Initialize ElevenLabs processor
        try:
            self.elevenlabs_processor = ElevenLabsProcessor(api_key=api_key)
            logger.info("ElevenLabs processor initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize ElevenLabs processor: {e}")

        # Initialize quality validator
        self.quality_validator = AudioQualityEnhancementValidator()

        logger.info(
            f"Maritime integration test initialized - scenario: {test_scenario}"
        )

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()

    def cleanup(self):
        """Clean up temporary files and resources"""
        try:
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
                logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
        except Exception as e:
            logger.warning(f"Error during cleanup: {e}")

    async def test_elevenlabs_api_availability(self) -> bool:
        """Test if ElevenLabs API is available and working"""
        if not self.elevenlabs_processor:
            return False

        try:
            # Create a simple test audio file
            test_audio = self.generate_test_audio(duration=5.0)

            # Try to process with minimal settings
            result = await self.elevenlabs_processor.process_audio(
                test_audio, str(self.temp_dir / "api_test_output.mp3"), quality="DRAFT"
            )

            logger.info(
                f"ElevenLabs API availability test: {'SUCCESS' if result else 'FAILED'}"
            )
            return bool(result)

        except Exception as e:
            logger.warning(f"ElevenLabs API availability test failed: {e}")
            return False

    async def test_hardware_integration(self) -> bool:
        """Test maritime hardware integration"""
        try:
            self.maritime_capture = MaritimeAviationCapture()
            hardware_available = await self.maritime_capture.validate_hardware()

            if hardware_available:
                # Test basic RF capture
                test_freq = 156.800  # Ch16
                await self.maritime_capture.set_frequency(test_freq)

                # Short capture test
                audio_data = await self.maritime_capture.capture_audio(duration=5)
                hardware_working = audio_data is not None

                logger.info(
                    f"Hardware integration test: {'SUCCESS' if hardware_working else 'FAILED'}"
                )
                return hardware_working
            else:
                logger.info("Hardware not available - will use synthetic audio")
                return False

        except Exception as e:
            logger.warning(f"Hardware integration test failed: {e}")
            return False

    def generate_test_audio(
        self,
        duration: float = 30.0,
        frequency: float = 156.800,
        noise_type: str = "maritime",
    ) -> str:
        """Generate realistic maritime test audio"""
        sample_rate = 48000
        t = np.linspace(0, duration, int(sample_rate * duration))

        # Base FM signal with voice characteristics
        carrier = np.sin(2 * np.pi * 1000 * t)  # 1kHz carrier

        # Add voice-like modulation
        voice_freq = 400 + 200 * np.sin(
            2 * np.pi * 3 * t
        )  # Variable frequency (300-600 Hz)
        voice_signal = 0.7 * np.sin(2 * np.pi * voice_freq * t)

        # Add maritime-specific noise patterns
        if noise_type == "maritime":
            # Engine noise (low frequency rumble)
            engine_noise = 0.2 * np.sin(2 * np.pi * 60 * t) + 0.1 * np.sin(
                2 * np.pi * 120 * t
            )

            # Wave/water noise (broadband)
            water_noise = 0.15 * np.random.normal(0, 1, len(t))

            # RF static
            rf_static = 0.1 * np.random.normal(0, 1, len(t))

            # Mediterranean interference (50Hz power line hum)
            med_interference = 0.05 * np.sin(2 * np.pi * 50 * t)

            # Combine all noise sources
            noise = engine_noise + water_noise + rf_static + med_interference
        else:
            # Generic noise
            noise = 0.2 * np.random.normal(0, 1, len(t))

        # Combine signal and noise
        signal = carrier + voice_signal + noise

        # Add some fading (signal strength variations)
        fading = 0.8 + 0.2 * np.sin(2 * np.pi * 0.1 * t)  # Slow fading
        signal *= fading

        # Normalize
        signal = signal / np.max(np.abs(signal)) * 0.8

        # Save to file
        filename = (
            self.temp_dir / f"test_maritime_{frequency:.1f}MHz_{duration:.0f}s.wav"
        )
        wavfile.write(str(filename), sample_rate, (signal * 32767).astype(np.int16))

        logger.info(f"Generated test audio: {filename}")
        return str(filename)

    async def capture_real_maritime_audio(
        self, channel_name: str, channel_info: Dict[str, Any]
    ) -> Optional[str]:
        """Capture real maritime audio for testing"""
        if not self.maritime_capture:
            return None

        try:
            frequency = channel_info["freq"]
            duration = self.config["capture_duration"]

            logger.info(f"Capturing {channel_name} ({frequency}MHz) for {duration}s")

            # Set frequency and capture
            await self.maritime_capture.set_frequency(frequency)
            audio_data = await self.maritime_capture.capture_audio(duration)

            if audio_data is not None:
                # Save to file
                filename = self.temp_dir / f"real_{channel_name}_{duration}s.wav"
                wavfile.write(str(filename), 48000, audio_data)

                logger.info(f"Captured real audio: {filename}")
                return str(filename)

        except Exception as e:
            logger.warning(f"Real audio capture failed for {channel_name}: {e}")

        return None

    async def test_single_quality_preset(
        self, input_file: str, quality_preset: str
    ) -> ElevenLabsTestResult:
        """Test ElevenLabs processing with a single quality preset"""
        start_time = time.time()

        try:
            # Output file path
            input_path = Path(input_file)
            output_file = (
                self.temp_dir / f"processed_{input_path.stem}_{quality_preset}.mp3"
            )

            # Get original file size
            original_size = os.path.getsize(input_file)

            # Process with ElevenLabs
            logger.info(f"Processing {input_path.name} with {quality_preset} quality")

            api_start_time = time.time()
            result = await self.elevenlabs_processor.process_audio(
                input_file, str(output_file), quality=quality_preset
            )
            api_response_time = time.time() - api_start_time

            processing_time = time.time() - start_time

            if result:
                # Check if file was created
                if output_file.exists():
                    processed_size = os.path.getsize(output_file)

                    # Calculate SNR improvement using quality validator
                    snr_improvement = None
                    try:
                        quality_result = self.quality_validator.validate_enhancement(
                            input_file, str(output_file)
                        )
                        snr_improvement = quality_result.improvement_metrics.get(
                            "snr_improvement_db"
                        )
                    except Exception as e:
                        logger.warning(f"Quality validation failed: {e}")

                    # Estimate API cost (placeholder - actual cost would come from ElevenLabs API response)
                    audio_duration_minutes = (
                        self._estimate_audio_duration(input_file) / 60.0
                    )
                    estimated_cost = self._estimate_processing_cost(
                        audio_duration_minutes, quality_preset
                    )

                    # Check if this was a cache hit
                    cache_hit = hasattr(result, "cache_hit") and result.cache_hit

                    # Update total cost
                    if not cache_hit:
                        self.total_cost_accumulated += estimated_cost

                    return ElevenLabsTestResult(
                        test_name=f"{input_path.stem}_{quality_preset}",
                        input_file=input_file,
                        output_file=str(output_file),
                        quality_preset=quality_preset,
                        processing_time=processing_time,
                        api_cost=estimated_cost if not cache_hit else 0.0,
                        file_size_original=original_size,
                        file_size_processed=processed_size,
                        snr_improvement=snr_improvement,
                        success=True,
                        error_message=None,
                        cache_hit=cache_hit,
                        api_response_time=api_response_time,
                        metadata={
                            "audio_duration_minutes": audio_duration_minutes,
                            "compression_ratio": processed_size / original_size,
                            "quality_preset": quality_preset,
                        },
                    )
                else:
                    # Processing succeeded but no output file
                    raise Exception("Processing succeeded but output file not created")

            else:
                # Processing failed
                raise Exception("ElevenLabs processing returned False")

        except Exception as e:
            processing_time = time.time() - start_time

            return ElevenLabsTestResult(
                test_name=f"{Path(input_file).stem}_{quality_preset}",
                input_file=input_file,
                output_file=None,
                quality_preset=quality_preset,
                processing_time=processing_time,
                api_cost=0.0,
                file_size_original=os.path.getsize(input_file),
                file_size_processed=None,
                snr_improvement=None,
                success=False,
                error_message=str(e),
                cache_hit=False,
                api_response_time=0.0,
                metadata={},
            )

    async def test_maritime_channel(
        self,
        channel_name: str,
        channel_info: Dict[str, Any],
        use_real_capture: bool = True,
    ) -> List[ElevenLabsTestResult]:
        """Test ElevenLabs processing on a maritime channel with multiple quality presets"""
        results = []

        try:
            # Get audio for testing
            if use_real_capture:
                input_audio = await self.capture_real_maritime_audio(
                    channel_name, channel_info
                )
            else:
                input_audio = None

            # Fallback to synthetic audio
            if not input_audio:
                input_audio = self.generate_test_audio(
                    duration=self.config["capture_duration"],
                    frequency=channel_info["freq"],
                    noise_type="maritime",
                )

            # Test each quality preset
            for quality_preset in self.config["quality_presets"]:
                result = await self.test_single_quality_preset(
                    input_audio, quality_preset
                )
                results.append(result)
                self.test_results.append(result)

                logger.info(
                    f"Completed {channel_name} with {quality_preset}: "
                    f"{'SUCCESS' if result.success else 'FAILED'}"
                )

                # Brief pause between quality presets
                await asyncio.sleep(1)

        except Exception as e:
            logger.error(f"Failed to test maritime channel {channel_name}: {e}")

        return results

    async def test_batch_processing(
        self, audio_files: List[str]
    ) -> BatchProcessingResult:
        """Test batch processing capabilities"""
        start_time = time.time()
        results = []

        logger.info(f"Starting batch processing test with {len(audio_files)} files")

        try:
            # Process all files with STANDARD quality
            tasks = []
            for audio_file in audio_files:
                task = self.test_single_quality_preset(audio_file, "STANDARD")
                tasks.append(task)

            # Execute batch processing (with some concurrency)
            batch_size = min(3, len(tasks))  # Limit concurrent requests
            for i in range(0, len(tasks), batch_size):
                batch = tasks[i : i + batch_size]
                batch_results = await asyncio.gather(*batch, return_exceptions=True)

                for result in batch_results:
                    if isinstance(result, ElevenLabsTestResult):
                        results.append(result)
                    else:
                        logger.warning(f"Batch processing error: {result}")

                # Brief pause between batches
                await asyncio.sleep(2)

            # Calculate batch statistics
            successful_results = [r for r in results if r.success]
            failed_results = [r for r in results if not r.success]

            total_cost = sum(r.api_cost for r in results)
            total_processing_time = time.time() - start_time

            avg_snr_improvement = 0.0
            if successful_results:
                snr_improvements = [
                    r.snr_improvement
                    for r in successful_results
                    if r.snr_improvement is not None
                ]
                if snr_improvements:
                    avg_snr_improvement = np.mean(snr_improvements)

            cache_hits = sum(1 for r in results if r.cache_hit)
            cache_hit_rate = cache_hits / len(results) if results else 0

            # Calculate cost efficiency score
            cost_per_success = (
                total_cost / len(successful_results)
                if successful_results
                else float("inf")
            )
            target_cost = (
                self.COST_THRESHOLDS["max_cost_per_minute"] * 0.5
            )  # 30s average
            cost_efficiency_score = min(target_cost / (cost_per_success + 1e-10), 1.0)

            return BatchProcessingResult(
                total_files=len(audio_files),
                successful_processes=len(successful_results),
                failed_processes=len(failed_results),
                total_cost=total_cost,
                total_processing_time=total_processing_time,
                average_snr_improvement=avg_snr_improvement,
                cache_hit_rate=cache_hit_rate,
                individual_results=results,
                cost_efficiency_score=cost_efficiency_score,
            )

        except Exception as e:
            logger.error(f"Batch processing test failed: {e}")

            return BatchProcessingResult(
                total_files=len(audio_files),
                successful_processes=0,
                failed_processes=len(audio_files),
                total_cost=0.0,
                total_processing_time=time.time() - start_time,
                average_snr_improvement=0.0,
                cache_hit_rate=0.0,
                individual_results=[],
                cost_efficiency_score=0.0,
            )

    async def test_error_handling_scenarios(self) -> List[ElevenLabsTestResult]:
        """Test various error scenarios and fallback behaviors"""
        error_tests = []

        # Test 1: Invalid audio file
        try:
            invalid_file = self.temp_dir / "invalid.wav"
            invalid_file.write_text("not an audio file")

            result = await self.test_single_quality_preset(str(invalid_file), "DRAFT")
            error_tests.append(result)
        except Exception as e:
            logger.info(f"Invalid audio file test handled correctly: {e}")

        # Test 2: Very short audio (less than minimum)
        try:
            short_audio = self.generate_test_audio(
                duration=1.0
            )  # Too short for ElevenLabs
            result = await self.test_single_quality_preset(short_audio, "STANDARD")
            error_tests.append(result)
        except Exception as e:
            logger.info(f"Short audio test handled correctly: {e}")

        # Test 3: Very long audio (potential timeout)
        try:
            long_audio = self.generate_test_audio(duration=300.0)  # 5 minutes
            result = await self.test_single_quality_preset(long_audio, "HIGH")
            error_tests.append(result)
        except Exception as e:
            logger.info(f"Long audio test handled correctly: {e}")

        return error_tests

    def _estimate_audio_duration(self, audio_file: str) -> float:
        """Estimate audio duration in seconds"""
        try:
            sr, data = wavfile.read(audio_file)
            return len(data) / sr
        except:
            return self.config["capture_duration"]  # Fallback

    def _estimate_processing_cost(
        self, duration_minutes: float, quality_preset: str
    ) -> float:
        """Estimate processing cost based on duration and quality"""
        # Placeholder cost model (would use actual ElevenLabs pricing)
        base_cost_per_minute = {"DRAFT": 0.03, "STANDARD": 0.06, "HIGH": 0.12}

        return duration_minutes * base_cost_per_minute.get(quality_preset, 0.06)

    def generate_recommendations(
        self, summary: MaritimeIntegrationSummary
    ) -> List[str]:
        """Generate optimization recommendations based on test results"""
        recommendations = []

        # Cost optimization
        if summary.total_api_cost > self.COST_THRESHOLDS["max_daily_budget"] * 0.5:
            recommendations.append(
                "Consider using DRAFT quality for initial processing, "
                "upgrade to STANDARD/HIGH only for critical communications"
            )

        # Quality recommendations
        if summary.average_quality_improvement < 3.0:  # Less than 3dB SNR improvement
            recommendations.append(
                "Audio quality improvements are below optimal. "
                "Verify RF capture settings and antenna positioning"
            )

        # Malta-specific recommendations
        malta_results = summary.malta_channel_results
        if "Ch16_Emergency" in malta_results:
            ch16_quality = malta_results["Ch16_Emergency"].get("quality_score", 0)
            if ch16_quality < 0.8:
                recommendations.append(
                    "Channel 16 (Emergency) quality is suboptimal. "
                    "Consider upgrading antenna system or using higher ElevenLabs quality preset"
                )

        # Performance recommendations
        avg_processing_time = summary.performance_benchmarks.get(
            "avg_processing_time", 0
        )
        if avg_processing_time > 60:  # More than 1 minute per 30s audio
            recommendations.append(
                "Processing times are high. Consider batch processing for non-critical audio"
            )

        # API availability
        if not summary.elevenlabs_api_available:
            recommendations.append(
                "ElevenLabs API unavailable. Ensure API key is valid and implement local fallback processing"
            )

        # Success rate
        success_rate = (
            summary.successful_tests / summary.total_tests_run
            if summary.total_tests_run > 0
            else 0
        )
        if success_rate < 0.9:
            recommendations.append(
                f"Test success rate ({success_rate:.1%}) is below target. "
                "Review error logs and improve error handling"
            )

        return recommendations

    async def run_comprehensive_maritime_test(self) -> MaritimeIntegrationSummary:
        """Run comprehensive maritime integration test"""
        logger.info("Starting comprehensive ElevenLabs maritime integration test")

        # 1. Test hardware integration
        hardware_available = await self.test_hardware_integration()

        # 2. Test ElevenLabs API availability
        api_available = await self.test_elevenlabs_api_availability()

        if not api_available:
            logger.warning("ElevenLabs API not available - some tests will be skipped")

        # 3. Test individual maritime channels
        channels_to_test = list(self.MALTA_TEST_CHANNELS.items())[
            : self.config["channels_to_test"]
        ]
        malta_results = {}

        for channel_name, channel_info in channels_to_test:
            if api_available:
                channel_results = await self.test_maritime_channel(
                    channel_name, channel_info, use_real_capture=hardware_available
                )

                # Summarize channel results
                if channel_results:
                    successful_tests = [r for r in channel_results if r.success]
                    if successful_tests:
                        avg_snr = np.mean(
                            [
                                r.snr_improvement
                                for r in successful_tests
                                if r.snr_improvement is not None
                            ]
                        )
                        avg_cost = np.mean([r.api_cost for r in successful_tests])
                        quality_score = len(successful_tests) / len(channel_results)

                        malta_results[channel_name] = {
                            "avg_snr_improvement": (
                                float(avg_snr) if not np.isnan(avg_snr) else 0.0
                            ),
                            "avg_cost": float(avg_cost),
                            "quality_score": float(quality_score),
                        }

        # 4. Test batch processing (if we have enough files)
        if api_available and len(self.test_results) >= 3:
            test_files = [r.input_file for r in self.test_results if r.success][:5]
            batch_result = await self.test_batch_processing(test_files)
            logger.info(
                f"Batch processing completed: {batch_result.successful_processes}/{batch_result.total_files}"
            )

        # 5. Test error handling scenarios
        if api_available:
            error_tests = await self.test_error_handling_scenarios()
            self.test_results.extend(error_tests)

        # 6. Calculate summary statistics
        successful_tests = [r for r in self.test_results if r.success]
        failed_tests = [r for r in self.test_results if not r.success]

        avg_quality_improvement = 0.0
        if successful_tests:
            quality_improvements = [
                r.snr_improvement
                for r in successful_tests
                if r.snr_improvement is not None
            ]
            if quality_improvements:
                avg_quality_improvement = np.mean(quality_improvements)

        # Performance benchmarks
        performance_benchmarks = {}
        if successful_tests:
            performance_benchmarks = {
                "avg_processing_time": float(
                    np.mean([r.processing_time for r in successful_tests])
                ),
                "avg_api_response_time": float(
                    np.mean([r.api_response_time for r in successful_tests])
                ),
                "cache_hit_rate": float(
                    np.mean([r.cache_hit for r in successful_tests])
                ),
                "avg_compression_ratio": float(
                    np.mean(
                        [
                            r.metadata.get("compression_ratio", 1.0)
                            for r in successful_tests
                            if "compression_ratio" in r.metadata
                        ]
                    )
                ),
            }

        # Generate summary
        summary = MaritimeIntegrationSummary(
            hardware_test_passed=hardware_available,
            elevenlabs_api_available=api_available,
            total_tests_run=len(self.test_results),
            successful_tests=len(successful_tests),
            failed_tests=len(failed_tests),
            total_api_cost=self.total_cost_accumulated,
            average_quality_improvement=float(avg_quality_improvement),
            malta_channel_results=malta_results,
            performance_benchmarks=performance_benchmarks,
            recommendations=self.generate_recommendations,
            timestamp=datetime.now().isoformat(),
        )

        # Generate recommendations
        summary.recommendations = self.generate_recommendations(summary)

        logger.info(
            f"Maritime integration test completed: "
            f"{summary.successful_tests}/{summary.total_tests_run} successful"
        )

        return summary

    def export_results(
        self, output_file: str, summary: MaritimeIntegrationSummary
    ) -> bool:
        """Export test results to JSON file"""
        try:
            output_data = {
                "summary": asdict(summary),
                "detailed_results": [asdict(result) for result in self.test_results],
                "test_configuration": {
                    "scenario": self.test_scenario,
                    "config": self.config,
                    "cost_thresholds": self.COST_THRESHOLDS,
                    "malta_channels": self.MALTA_TEST_CHANNELS,
                },
                "export_timestamp": datetime.now().isoformat(),
            }

            with open(output_file, "w") as f:
                json.dump(output_data, f, indent=2, default=str)

            logger.info(f"Test results exported to: {output_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export results: {e}")
            return False


async def main():
    """Main test execution"""
    import argparse

    parser = argparse.ArgumentParser(description="ElevenLabs Maritime Integration Test")
    parser.add_argument(
        "--scenario",
        choices=["quick", "standard", "comprehensive"],
        default="standard",
        help="Test scenario to run",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="elevenlabs_maritime_test_results.json",
        help="Output file for test results",
    )
    parser.add_argument("--api-key", type=str, help="ElevenLabs API key")
    parser.add_argument(
        "--no-hardware",
        action="store_true",
        help="Skip hardware tests and use synthetic audio only",
    )

    args = parser.parse_args()

    # Run test
    async with ElevenLabsMaritimeIntegrationTest(
        args.scenario, args.api_key
    ) as test_runner:
        try:
            summary = await test_runner.run_comprehensive_maritime_test()

            # Export results
            test_runner.export_results(args.output, summary)

            # Print summary
            print("\n" + "=" * 80)
            print("ELEVENLABS MARITIME INTEGRATION TEST SUMMARY")
            print("=" * 80)
            print(f"Test Scenario: {args.scenario}")
            print(
                f"Hardware Available: {'Yes' if summary.hardware_test_passed else 'No'}"
            )
            print(
                f"ElevenLabs API Available: {'Yes' if summary.elevenlabs_api_available else 'No'}"
            )
            print(f"Total Tests: {summary.total_tests_run}")
            print(f"Successful: {summary.successful_tests}")
            print(f"Failed: {summary.failed_tests}")
            print(
                f"Success Rate: {summary.successful_tests/summary.total_tests_run*100:.1f}%"
            )
            print(f"Total API Cost: ${summary.total_api_cost:.3f}")
            print(
                f"Average Quality Improvement: {summary.average_quality_improvement:.1f}dB"
            )

            print("\nMalta Channel Results:")
            for channel, results in summary.malta_channel_results.items():
                print(
                    f"  {channel}: SNR +{results['avg_snr_improvement']:.1f}dB, "
                    f"Cost ${results['avg_cost']:.3f}, "
                    f"Quality Score {results['quality_score']:.2f}"
                )

            print("\nPerformance Benchmarks:")
            for metric, value in summary.performance_benchmarks.items():
                print(f"  {metric}: {value:.3f}")

            print("\nRecommendations:")
            for i, rec in enumerate(summary.recommendations, 1):
                print(f"  {i}. {rec}")

            print(f"\nResults exported to: {args.output}")

            # Exit code based on results
            if summary.failed_tests == 0 and summary.elevenlabs_api_available:
                print("\n✅ All tests passed!")
                return 0
            else:
                print("\n⚠️  Some issues detected - check detailed results")
                return 1

        except Exception as e:
            logger.error(f"Test execution failed: {e}")
            return 1


if __name__ == "__main__":
    import sys

    sys.exit(asyncio.run(main()))
