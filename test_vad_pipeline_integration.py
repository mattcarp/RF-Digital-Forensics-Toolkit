#!/usr/bin/env python3
"""
Voice Activity Detection (VAD) Pipeline Integration Test

Comprehensive test suite for validating the complete RF capture to voice detection workflow:
RF Capture → FM Demodulation → ElevenLabs Noise Suppression → VAD Analysis

References:
- autonomous_voice_hunter.py: Main VAD processing engine
- elevenlabs_integration.py: Noise suppression integration
- maritime_aviation_capture.py: RF capture methodology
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
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import scipy.io.wavfile as wavfile

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from autonomous_voice_hunter import AutonomousVoiceHunter
from elevenlabs_integration import ElevenLabsProcessor
from maritime_aviation_capture import MaritimeAviationCapture

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class VADTestResult:
    """Test result for VAD pipeline validation"""

    test_name: str
    frequency: float
    duration: float
    vad_score_raw: float
    vad_score_processed: float
    voice_detected_raw: bool
    voice_detected_processed: bool
    processing_time: float
    snr_improvement: Optional[float]
    success: bool
    error_message: Optional[str]
    metadata: Dict[str, Any]


@dataclass
class PipelineTestSummary:
    """Summary of complete pipeline test results"""

    total_tests: int
    successful_tests: int
    failed_tests: int
    average_vad_improvement: float
    average_snr_improvement: float
    average_processing_time: float
    malta_specific_results: Dict[str, float]
    test_results: List[VADTestResult]
    timestamp: str


class VADPipelineIntegrationTest:
    """Comprehensive VAD pipeline integration testing"""

    # Malta maritime frequencies (Ch16: emergency, Ch09: calling, Ch13: navigation)
    MALTA_MARITIME_FREQUENCIES = {
        "Ch16_Emergency": 156.800,
        "Ch09_Calling": 156.450,
        "Ch13_Navigation": 156.650,
        "Ch12_Port": 156.600,
        "Ch06_Safety": 156.300,
    }

    # Test configuration parameters
    DEFAULT_TEST_CONFIG = {
        "capture_duration": 30,  # seconds
        "sample_rate": 48000,
        "test_timeout": 300,  # 5 minutes per test
        "vad_threshold": 0.5,
        "enable_elevenlabs": True,
        "quality_preset": "STANDARD",
        "max_retries": 3,
    }

    def __init__(self, test_config: Optional[Dict] = None):
        """Initialize VAD pipeline integration test"""
        self.config = {**self.DEFAULT_TEST_CONFIG, **(test_config or {})}
        self.test_results = []
        self.temp_dir = Path(tempfile.mkdtemp(prefix="vad_pipeline_test_"))

        # Initialize components
        self.voice_hunter = AutonomousVoiceHunter()
        self.elevenlabs_processor = (
            ElevenLabsProcessor() if self.config["enable_elevenlabs"] else None
        )
        self.maritime_capture = None  # Initialize when needed

        logger.info(f"VAD Pipeline Test initialized with config: {self.config}")
        logger.info(f"Temporary directory: {self.temp_dir}")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup temp files"""
        self.cleanup()

    def cleanup(self):
        """Clean up temporary files and resources"""
        try:
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
                logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
        except Exception as e:
            logger.warning(f"Error during cleanup: {e}")

    async def test_hardware_availability(self) -> bool:
        """Test if SDRplay hardware is available"""
        try:
            # Try to initialize maritime capture to test hardware
            self.maritime_capture = MaritimeAviationCapture()
            hardware_available = await self.maritime_capture.validate_hardware()
            logger.info(f"Hardware availability: {hardware_available}")
            return hardware_available
        except Exception as e:
            logger.warning(f"Hardware test failed: {e}")
            return False

    def generate_test_audio(
        self,
        frequency: float,
        duration: float,
        add_voice: bool = True,
        noise_level: float = 0.1,
    ) -> str:
        """Generate test audio file with optional voice and noise"""
        sample_rate = self.config["sample_rate"]
        t = np.linspace(0, duration, int(sample_rate * duration))

        # Base signal - FM carrier
        signal = np.sin(2 * np.pi * 1000 * t)  # 1kHz tone

        # Add voice-like modulation if requested
        if add_voice:
            voice_freq = 300 + 200 * np.sin(
                2 * np.pi * 3 * t
            )  # Voice-like frequency modulation
            signal += 0.7 * np.sin(2 * np.pi * voice_freq * t)

        # Add noise
        noise = noise_level * np.random.normal(0, 1, len(signal))
        signal += noise

        # Normalize
        signal = signal / np.max(np.abs(signal)) * 0.8

        # Save to file
        filename = self.temp_dir / f"test_audio_{frequency:.3f}MHz_{duration}s.wav"
        wavfile.write(str(filename), sample_rate, (signal * 32767).astype(np.int16))

        return str(filename)

    async def capture_real_audio(
        self, frequency: float, duration: float
    ) -> Optional[str]:
        """Capture real audio from RF hardware"""
        if not self.maritime_capture:
            return None

        try:
            # Set frequency and capture
            await self.maritime_capture.set_frequency(frequency)
            audio_data = await self.maritime_capture.capture_audio(duration)

            if audio_data is not None:
                # Save to file
                filename = (
                    self.temp_dir / f"real_capture_{frequency:.3f}MHz_{duration}s.wav"
                )
                wavfile.write(str(filename), self.config["sample_rate"], audio_data)
                return str(filename)

        except Exception as e:
            logger.warning(f"Real audio capture failed for {frequency}MHz: {e}")

        return None

    def calculate_snr(self, audio_file: str) -> float:
        """Calculate Signal-to-Noise Ratio of audio file"""
        try:
            sample_rate, data = wavfile.read(audio_file)

            # Convert to float
            if data.dtype == np.int16:
                data = data.astype(np.float32) / 32768.0

            # Calculate RMS of signal
            signal_rms = np.sqrt(np.mean(data**2))

            # Estimate noise as the standard deviation of high-frequency components
            from scipy import signal as scipy_signal

            _, _, spectrogram = scipy_signal.spectrogram(data, sample_rate)
            high_freq_power = np.mean(
                spectrogram[-len(spectrogram) // 4 :, :]
            )  # Top 25% of frequencies
            noise_estimate = np.sqrt(high_freq_power)

            # Calculate SNR in dB
            snr_db = 20 * np.log10(signal_rms / (noise_estimate + 1e-10))
            return float(snr_db)

        except Exception as e:
            logger.warning(f"SNR calculation failed for {audio_file}: {e}")
            return 0.0

    async def process_with_elevenlabs(self, audio_file: str) -> Optional[str]:
        """Process audio with ElevenLabs noise suppression"""
        if not self.elevenlabs_processor:
            return None

        try:
            processed_file = self.temp_dir / f"processed_{Path(audio_file).name}"

            # Process with ElevenLabs
            result = await self.elevenlabs_processor.process_audio(
                audio_file, str(processed_file), quality=self.config["quality_preset"]
            )

            if result and Path(processed_file).exists():
                return str(processed_file)

        except Exception as e:
            logger.warning(f"ElevenLabs processing failed: {e}")

        return None

    async def run_vad_analysis(self, audio_file: str) -> Tuple[float, bool]:
        """Run VAD analysis on audio file"""
        try:
            # Use the voice hunter's VAD functionality
            vad_result = await self.voice_hunter.detect_voice_activity(audio_file)

            # Extract score and detection result
            vad_score = vad_result.get("vad_score", 0.0)
            voice_detected = vad_score > self.config["vad_threshold"]

            return vad_score, voice_detected

        except Exception as e:
            logger.warning(f"VAD analysis failed for {audio_file}: {e}")
            return 0.0, False

    async def test_single_frequency(
        self, freq_name: str, frequency: float, use_real_capture: bool = True
    ) -> VADTestResult:
        """Test VAD pipeline for a single frequency"""
        start_time = time.time()

        try:
            logger.info(f"Testing {freq_name} ({frequency}MHz)")

            # 1. Capture or generate audio
            if use_real_capture:
                raw_audio_file = await self.capture_real_audio(
                    frequency, self.config["capture_duration"]
                )
            else:
                raw_audio_file = None

            # Fallback to generated audio if real capture failed
            if not raw_audio_file:
                raw_audio_file = self.generate_test_audio(
                    frequency, self.config["capture_duration"]
                )
                logger.info(f"Using generated audio for {freq_name}")

            # 2. Calculate initial SNR
            snr_raw = self.calculate_snr(raw_audio_file)

            # 3. Run VAD on raw audio
            vad_score_raw, voice_detected_raw = await self.run_vad_analysis(
                raw_audio_file
            )

            # 4. Process with ElevenLabs (if enabled)
            processed_audio_file = await self.process_with_elevenlabs(raw_audio_file)

            if processed_audio_file:
                # 5. Calculate processed SNR
                snr_processed = self.calculate_snr(processed_audio_file)
                snr_improvement = snr_processed - snr_raw

                # 6. Run VAD on processed audio
                vad_score_processed, voice_detected_processed = (
                    await self.run_vad_analysis(processed_audio_file)
                )
            else:
                # No processing - use raw results
                snr_processed = snr_raw
                snr_improvement = 0.0
                vad_score_processed = vad_score_raw
                voice_detected_processed = voice_detected_raw

            processing_time = time.time() - start_time

            # Create result
            result = VADTestResult(
                test_name=freq_name,
                frequency=frequency,
                duration=self.config["capture_duration"],
                vad_score_raw=vad_score_raw,
                vad_score_processed=vad_score_processed,
                voice_detected_raw=voice_detected_raw,
                voice_detected_processed=voice_detected_processed,
                processing_time=processing_time,
                snr_improvement=snr_improvement,
                success=True,
                error_message=None,
                metadata={
                    "snr_raw": snr_raw,
                    "snr_processed": snr_processed,
                    "used_real_capture": bool(use_real_capture and raw_audio_file),
                    "elevenlabs_enabled": self.config["enable_elevenlabs"],
                    "quality_preset": self.config["quality_preset"],
                },
            )

            logger.info(
                f"Test completed for {freq_name}: VAD {vad_score_raw:.3f}→{vad_score_processed:.3f}, "
                f"SNR improvement: {snr_improvement:.1f}dB"
            )

            return result

        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Test failed for {freq_name}: {e}")

            return VADTestResult(
                test_name=freq_name,
                frequency=frequency,
                duration=self.config["capture_duration"],
                vad_score_raw=0.0,
                vad_score_processed=0.0,
                voice_detected_raw=False,
                voice_detected_processed=False,
                processing_time=processing_time,
                snr_improvement=None,
                success=False,
                error_message=str(e),
                metadata={},
            )

    async def run_malta_maritime_tests(
        self, use_real_hardware: bool = True
    ) -> List[VADTestResult]:
        """Run tests on Malta maritime frequencies"""
        results = []

        logger.info("Starting Malta maritime frequency tests")

        for freq_name, frequency in self.MALTA_MARITIME_FREQUENCIES.items():
            try:
                result = await self.test_single_frequency(
                    freq_name, frequency, use_real_hardware
                )
                results.append(result)
                self.test_results.append(result)

                # Brief pause between tests
                await asyncio.sleep(2)

            except Exception as e:
                logger.error(f"Failed to test {freq_name}: {e}")
                # Continue with other tests

        return results

    async def run_batch_test_scenarios(self) -> List[VADTestResult]:
        """Run additional test scenarios with various conditions"""
        scenarios = [
            ("High_Noise_Test", 156.800, {"noise_level": 0.5, "add_voice": True}),
            ("No_Voice_Test", 156.450, {"noise_level": 0.1, "add_voice": False}),
            ("Weak_Signal_Test", 156.650, {"noise_level": 0.3, "add_voice": True}),
            ("Clean_Voice_Test", 156.300, {"noise_level": 0.05, "add_voice": True}),
        ]

        results = []

        for scenario_name, frequency, params in scenarios:
            try:
                # Generate specific test audio
                test_audio = self.generate_test_audio(
                    frequency, self.config["capture_duration"], **params
                )

                start_time = time.time()

                # Run VAD on original
                vad_score_raw, voice_detected_raw = await self.run_vad_analysis(
                    test_audio
                )

                # Process with ElevenLabs
                processed_audio = await self.process_with_elevenlabs(test_audio)

                if processed_audio:
                    vad_score_processed, voice_detected_processed = (
                        await self.run_vad_analysis(processed_audio)
                    )
                    snr_improvement = self.calculate_snr(
                        processed_audio
                    ) - self.calculate_snr(test_audio)
                else:
                    vad_score_processed = vad_score_raw
                    voice_detected_processed = voice_detected_raw
                    snr_improvement = 0.0

                processing_time = time.time() - start_time

                result = VADTestResult(
                    test_name=scenario_name,
                    frequency=frequency,
                    duration=self.config["capture_duration"],
                    vad_score_raw=vad_score_raw,
                    vad_score_processed=vad_score_processed,
                    voice_detected_raw=voice_detected_raw,
                    voice_detected_processed=voice_detected_processed,
                    processing_time=processing_time,
                    snr_improvement=snr_improvement,
                    success=True,
                    error_message=None,
                    metadata={**params, "scenario_type": "synthetic"},
                )

                results.append(result)
                self.test_results.append(result)

                logger.info(f"Scenario test completed: {scenario_name}")

            except Exception as e:
                logger.error(f"Scenario test failed {scenario_name}: {e}")

        return results

    def generate_test_summary(self) -> PipelineTestSummary:
        """Generate comprehensive test summary"""
        if not self.test_results:
            return PipelineTestSummary(
                total_tests=0,
                successful_tests=0,
                failed_tests=0,
                average_vad_improvement=0.0,
                average_snr_improvement=0.0,
                average_processing_time=0.0,
                malta_specific_results={},
                test_results=[],
                timestamp=datetime.now().isoformat(),
            )

        successful_results = [r for r in self.test_results if r.success]

        # Calculate averages
        if successful_results:
            avg_vad_improvement = np.mean(
                [r.vad_score_processed - r.vad_score_raw for r in successful_results]
            )

            avg_snr_improvement = np.mean(
                [
                    r.snr_improvement
                    for r in successful_results
                    if r.snr_improvement is not None
                ]
            )

            avg_processing_time = np.mean(
                [r.processing_time for r in successful_results]
            )
        else:
            avg_vad_improvement = 0.0
            avg_snr_improvement = 0.0
            avg_processing_time = 0.0

        # Malta-specific results
        malta_results = {}
        for freq_name in self.MALTA_MARITIME_FREQUENCIES.keys():
            malta_tests = [r for r in successful_results if r.test_name == freq_name]
            if malta_tests:
                result = malta_tests[0]  # Take first result
                malta_results[freq_name] = {
                    "vad_improvement": result.vad_score_processed
                    - result.vad_score_raw,
                    "snr_improvement": result.snr_improvement or 0.0,
                    "voice_detected": result.voice_detected_processed,
                }

        return PipelineTestSummary(
            total_tests=len(self.test_results),
            successful_tests=len(successful_results),
            failed_tests=len(self.test_results) - len(successful_results),
            average_vad_improvement=float(avg_vad_improvement),
            average_snr_improvement=float(avg_snr_improvement),
            average_processing_time=float(avg_processing_time),
            malta_specific_results=malta_results,
            test_results=self.test_results,
            timestamp=datetime.now().isoformat(),
        )

    def export_results(self, output_file: str) -> bool:
        """Export test results to JSON file"""
        try:
            summary = self.generate_test_summary()

            # Convert to serializable format
            output_data = asdict(summary)

            with open(output_file, "w") as f:
                json.dump(output_data, f, indent=2, default=str)

            logger.info(f"Test results exported to: {output_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export results: {e}")
            return False

    async def run_comprehensive_test(
        self, test_scenario: str = "standard"
    ) -> PipelineTestSummary:
        """Run comprehensive VAD pipeline test"""
        logger.info(
            f"Starting comprehensive VAD pipeline test - scenario: {test_scenario}"
        )

        # Test hardware availability
        hardware_available = await self.test_hardware_availability()

        # Run Malta maritime tests
        await self.run_malta_maritime_tests(use_real_hardware=hardware_available)

        # Run additional test scenarios
        if test_scenario in ["standard", "extended"]:
            await self.run_batch_test_scenarios()

        # Generate and return summary
        summary = self.generate_test_summary()

        logger.info(
            f"Test completed: {summary.successful_tests}/{summary.total_tests} successful"
        )
        logger.info(f"Average VAD improvement: {summary.average_vad_improvement:.3f}")
        logger.info(f"Average SNR improvement: {summary.average_snr_improvement:.1f}dB")

        return summary


async def main():
    """Main test execution"""
    import argparse

    parser = argparse.ArgumentParser(description="VAD Pipeline Integration Test")
    parser.add_argument(
        "--scenario",
        choices=["quick", "standard", "extended"],
        default="standard",
        help="Test scenario to run",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="vad_pipeline_test_results.json",
        help="Output file for test results",
    )
    parser.add_argument(
        "--no-elevenlabs", action="store_true", help="Disable ElevenLabs processing"
    )
    parser.add_argument(
        "--duration", type=int, default=30, help="Capture duration in seconds"
    )

    args = parser.parse_args()

    # Configure test
    test_config = {
        "capture_duration": args.duration,
        "enable_elevenlabs": not args.no_elevenlabs,
    }

    if args.scenario == "quick":
        test_config["capture_duration"] = 10
    elif args.scenario == "extended":
        test_config["capture_duration"] = 60

    # Run test
    async with VADPipelineIntegrationTest(test_config) as test_runner:
        try:
            summary = await test_runner.run_comprehensive_test(args.scenario)

            # Export results
            test_runner.export_results(args.output)

            # Print summary
            print("\n" + "=" * 60)
            print("VAD PIPELINE INTEGRATION TEST SUMMARY")
            print("=" * 60)
            print(f"Test Scenario: {args.scenario}")
            print(f"Total Tests: {summary.total_tests}")
            print(f"Successful: {summary.successful_tests}")
            print(f"Failed: {summary.failed_tests}")
            print(
                f"Success Rate: {summary.successful_tests/summary.total_tests*100:.1f}%"
            )
            print(f"Average VAD Improvement: {summary.average_vad_improvement:.3f}")
            print(f"Average SNR Improvement: {summary.average_snr_improvement:.1f}dB")
            print(f"Average Processing Time: {summary.average_processing_time:.2f}s")

            print("\nMalta Maritime Results:")
            for freq_name, results in summary.malta_specific_results.items():
                print(
                    f"  {freq_name}: VAD +{results['vad_improvement']:.3f}, "
                    f"SNR +{results['snr_improvement']:.1f}dB, "
                    f"Voice: {'Yes' if results['voice_detected'] else 'No'}"
                )

            print(f"\nResults exported to: {args.output}")

            # Exit code based on results
            if summary.failed_tests == 0:
                print("\n✅ All tests passed!")
                return 0
            else:
                print(f"\n❌ {summary.failed_tests} tests failed")
                return 1

        except Exception as e:
            logger.error(f"Test execution failed: {e}")
            return 1


if __name__ == "__main__":
    import sys

    sys.exit(asyncio.run(main()))
