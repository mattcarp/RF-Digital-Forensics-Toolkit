#!/usr/bin/env python3
"""
ElevenLabs API Mock System for CI/CD Testing

Comprehensive mocking system that mimics ElevenLabs API behavior for reliable
testing without external dependencies. Provides realistic processing simulation,
cost tracking, and configurable failure scenarios.

References:
- elevenlabs_integration.py: Real ElevenLabs processor interface
"""

import asyncio
import logging
import os
import shutil
import sys
import tempfile
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import patch

import numpy as np
import scipy.io.wavfile as wavfile
import scipy.signal as signal

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class MockProcessingResult:
    """Result of mock ElevenLabs processing"""

    success: bool
    output_file: Optional[str]
    processing_time: float
    estimated_cost: float
    cache_hit: bool
    metadata: Dict[str, Any]
    error_message: Optional[str] = None


@dataclass
class MockApiConfiguration:
    """Configuration for mock API behavior"""

    # Processing simulation
    enable_processing: bool = True
    processing_delay_range: Tuple[float, float] = (0.5, 2.0)  # seconds
    quality_time_multipliers: Dict[str, float] = None

    # Failure simulation
    failure_rate: float = 0.0  # 0.0 = no failures, 1.0 = all failures
    network_failure_rate: float = 0.0
    timeout_failure_rate: float = 0.0
    rate_limit_failure_rate: float = 0.0

    # Caching simulation
    cache_enabled: bool = True
    cache_hit_rate: float = 0.3  # 30% cache hits

    # Cost simulation
    cost_per_minute: Dict[str, float] = None
    enable_cost_tracking: bool = True

    # Audio processing
    apply_noise_reduction: bool = True
    snr_improvement_range: Tuple[float, float] = (3.0, 8.0)  # dB
    output_format: str = "mp3"
    output_bitrate: int = 320  # kbps

    def __post_init__(self):
        """Set default values for complex fields"""
        if self.quality_time_multipliers is None:
            self.quality_time_multipliers = {"DRAFT": 0.5, "STANDARD": 1.0, "HIGH": 2.0}

        if self.cost_per_minute is None:
            self.cost_per_minute = {"DRAFT": 0.03, "STANDARD": 0.06, "HIGH": 0.12}


class MockElevenLabsProcessor:
    """Mock implementation of ElevenLabs processor for testing"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        config: Optional[MockApiConfiguration] = None,
    ):
        """Initialize mock ElevenLabs processor"""
        self.api_key = api_key or "mock_api_key"
        self.config = config or MockApiConfiguration()

        # Mock state
        self.total_cost = 0.0
        self.request_count = 0
        self.cache = {}
        self.processing_history = []

        # Create temp directory for mock outputs
        self.temp_dir = Path(tempfile.mkdtemp(prefix="mock_elevenlabs_"))

        logger.info(
            f"Mock ElevenLabs processor initialized with temp dir: {self.temp_dir}"
        )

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
                logger.info(f"Cleaned up mock temp directory: {self.temp_dir}")
        except Exception as e:
            logger.warning(f"Error during mock cleanup: {e}")

    def _simulate_failure(self) -> Optional[str]:
        """Simulate various API failure scenarios"""
        # Overall failure rate
        if np.random.random() < self.config.failure_rate:
            return "Mock API failure"

        # Network failure
        if np.random.random() < self.config.network_failure_rate:
            return "Network connection timeout"

        # Timeout failure
        if np.random.random() < self.config.timeout_failure_rate:
            return "Request timeout"

        # Rate limiting
        if np.random.random() < self.config.rate_limit_failure_rate:
            return "Rate limit exceeded"

        return None

    def _calculate_cache_key(self, input_file: str, quality: str) -> str:
        """Calculate cache key for input file and quality"""
        try:
            # Simple hash based on file size, quality, and basic audio properties
            file_size = os.path.getsize(input_file)
            file_mod_time = os.path.getmtime(input_file)
            cache_key = f"{file_size}_{file_mod_time}_{quality}"
            return cache_key
        except:
            return f"unknown_{quality}"

    def _is_cache_hit(self, cache_key: str) -> bool:
        """Determine if this should be a cache hit"""
        if not self.config.cache_enabled:
            return False

        # Check if we've seen this before
        if cache_key in self.cache:
            return True

        # Simulate cache hit rate for new requests
        is_hit = np.random.random() < self.config.cache_hit_rate
        if is_hit:
            # Add to cache for consistency
            self.cache[cache_key] = {"hit_count": 1, "first_seen": time.time()}

        return is_hit

    def _estimate_processing_time(self, input_file: str, quality: str) -> float:
        """Estimate processing time based on audio duration and quality"""
        try:
            # Get audio duration
            sr, data = wavfile.read(input_file)
            duration_seconds = len(data) / sr

            # Base processing time (faster than real-time)
            base_time = duration_seconds * 0.1  # 10% of audio duration

            # Quality multiplier
            quality_multiplier = self.config.quality_time_multipliers.get(quality, 1.0)
            base_time *= quality_multiplier

            # Add random variation
            min_delay, max_delay = self.config.processing_delay_range
            random_delay = np.random.uniform(min_delay, max_delay)

            return base_time + random_delay

        except Exception as e:
            logger.warning(f"Could not estimate processing time: {e}")
            return np.random.uniform(1.0, 3.0)

    def _calculate_cost(
        self, input_file: str, quality: str, cache_hit: bool = False
    ) -> float:
        """Calculate processing cost"""
        if not self.config.enable_cost_tracking or cache_hit:
            return 0.0

        try:
            # Get audio duration
            sr, data = wavfile.read(input_file)
            duration_minutes = len(data) / sr / 60.0

            # Cost per minute for quality level
            cost_per_min = self.config.cost_per_minute.get(quality, 0.06)

            return duration_minutes * cost_per_min

        except Exception as e:
            logger.warning(f"Could not calculate cost: {e}")
            return 0.05  # Default small cost

    def _apply_mock_noise_reduction(self, input_file: str, output_file: str) -> bool:
        """Apply mock noise reduction to simulate ElevenLabs processing"""
        try:
            # Load input audio
            sr, data = wavfile.read(input_file)

            # Convert to float
            if data.dtype == np.int16:
                data = data.astype(np.float32) / 32768.0

            # Ensure mono
            if len(data.shape) > 1:
                data = np.mean(data, axis=1)

            if self.config.apply_noise_reduction:
                # Simple noise reduction simulation

                # 1. High-pass filter to remove low-frequency noise
                highpass_cutoff = 80  # Hz
                b, a = signal.butter(2, highpass_cutoff / (sr / 2), btype="high")
                data = signal.filtfilt(b, a, data)

                # 2. Spectral subtraction (simple version)
                # Estimate noise from first 0.5 seconds
                noise_samples = min(int(0.5 * sr), len(data) // 4)
                noise_profile = np.mean(data[:noise_samples] ** 2)

                # Reduce noise-like components
                noise_reduction_factor = 0.3
                data_energy = data**2
                noise_mask = data_energy < (noise_profile * 2)
                data[noise_mask] *= noise_reduction_factor

                # 3. Gentle low-pass filter for smoothing
                lowpass_cutoff = 3400  # Hz (voice band)
                b, a = signal.butter(2, lowpass_cutoff / (sr / 2), btype="low")
                data = signal.filtfilt(b, a, data)

                # 4. Dynamic range compression (gentle)
                threshold = 0.1
                ratio = 4.0
                over_threshold = np.abs(data) > threshold
                data[over_threshold] = np.sign(data[over_threshold]) * (
                    threshold + (np.abs(data[over_threshold]) - threshold) / ratio
                )

                # 5. Normalize
                if np.max(np.abs(data)) > 0:
                    data = data / np.max(np.abs(data)) * 0.8

            # Save processed audio
            if self.config.output_format == "mp3":
                # For MP3, we'll save as WAV but with specific naming
                output_path = Path(output_file)
                if output_path.suffix.lower() != ".wav":
                    output_file = str(output_path.with_suffix(".wav"))

            # Convert back to int16
            data_int = (data * 32767).astype(np.int16)
            wavfile.write(output_file, sr, data_int)

            return True

        except Exception as e:
            logger.error(f"Mock noise reduction failed: {e}")
            return False

    async def process_audio(
        self, input_file: str, output_file: str, quality: str = "STANDARD", **kwargs
    ) -> MockProcessingResult:
        """Mock audio processing that simulates ElevenLabs API"""
        start_time = time.time()
        self.request_count += 1

        try:
            logger.info(
                f"Mock processing: {Path(input_file).name} -> {Path(output_file).name} (quality: {quality})"
            )

            # Validate inputs
            if not os.path.exists(input_file):
                return MockProcessingResult(
                    success=False,
                    output_file=None,
                    processing_time=0.1,
                    estimated_cost=0.0,
                    cache_hit=False,
                    metadata={},
                    error_message="Input file not found",
                )

            # Check for simulated failures
            failure_reason = self._simulate_failure()
            if failure_reason:
                return MockProcessingResult(
                    success=False,
                    output_file=None,
                    processing_time=np.random.uniform(0.5, 2.0),
                    estimated_cost=0.0,
                    cache_hit=False,
                    metadata={"failure_type": "api_error"},
                    error_message=failure_reason,
                )

            # Check cache
            cache_key = self._calculate_cache_key(input_file, quality)
            cache_hit = self._is_cache_hit(cache_key)

            # Estimate processing time and cost
            processing_time = (
                0.1
                if cache_hit
                else self._estimate_processing_time(input_file, quality)
            )
            cost = self._calculate_cost(input_file, quality, cache_hit)

            # Simulate processing delay
            if not cache_hit:
                await asyncio.sleep(processing_time)

            # Process audio (or simulate cached result)
            if cache_hit:
                # Simulate cached processing - just copy input to output with minimal processing
                shutil.copy2(input_file, output_file)
                logger.info(f"Mock cache hit for {Path(input_file).name}")
            else:
                # Perform mock noise reduction
                success = self._apply_mock_noise_reduction(input_file, output_file)
                if not success:
                    return MockProcessingResult(
                        success=False,
                        output_file=None,
                        processing_time=time.time() - start_time,
                        estimated_cost=0.0,
                        cache_hit=False,
                        metadata={},
                        error_message="Audio processing failed",
                    )

            # Update tracking
            self.total_cost += cost
            if not cache_hit:
                self.cache[cache_key] = {
                    "processing_time": processing_time,
                    "cost": cost,
                    "timestamp": datetime.now().isoformat(),
                }

            # Calculate SNR improvement simulation
            snr_improvement = np.random.uniform(*self.config.snr_improvement_range)

            # Create metadata
            metadata = {
                "quality_preset": quality,
                "input_file_size": os.path.getsize(input_file),
                "output_file_size": (
                    os.path.getsize(output_file) if os.path.exists(output_file) else 0
                ),
                "simulated_snr_improvement": snr_improvement,
                "cache_key": cache_key,
                "request_id": f"mock_req_{self.request_count}",
                "api_version": "mock_v1.0",
            }

            # Record processing history
            self.processing_history.append(
                {
                    "input_file": input_file,
                    "output_file": output_file,
                    "quality": quality,
                    "processing_time": time.time() - start_time,
                    "cost": cost,
                    "cache_hit": cache_hit,
                    "timestamp": datetime.now().isoformat(),
                }
            )

            result = MockProcessingResult(
                success=True,
                output_file=output_file,
                processing_time=time.time() - start_time,
                estimated_cost=cost,
                cache_hit=cache_hit,
                metadata=metadata,
            )

            logger.info(
                f"Mock processing completed: {Path(input_file).name} "
                f"({result.processing_time:.2f}s, ${cost:.3f}, cache_hit={cache_hit})"
            )

            return result

        except Exception as e:
            logger.error(f"Mock processing failed: {e}")
            return MockProcessingResult(
                success=False,
                output_file=None,
                processing_time=time.time() - start_time,
                estimated_cost=0.0,
                cache_hit=False,
                metadata={},
                error_message=str(e),
            )

    def get_usage_statistics(self) -> Dict[str, Any]:
        """Get mock usage statistics"""
        return {
            "total_requests": self.request_count,
            "total_cost": self.total_cost,
            "cache_entries": len(self.cache),
            "cache_hit_rate": len(
                [h for h in self.processing_history if h["cache_hit"]]
            )
            / max(self.request_count, 1),
            "average_processing_time": (
                np.mean([h["processing_time"] for h in self.processing_history])
                if self.processing_history
                else 0
            ),
            "processing_history": self.processing_history[-10:],  # Last 10 requests
        }


# Context manager for easy mocking


@asynccontextmanager
async def mock_elevenlabs_api(config: Optional[MockApiConfiguration] = None):
    """Context manager for mocking ElevenLabs API in tests"""
    mock_config = config or MockApiConfiguration()

    # Create mock processor
    with MockElevenLabsProcessor(config=mock_config) as mock_processor:

        # Patch the real ElevenLabs processor
        with patch("elevenlabs_integration.ElevenLabsProcessor") as mock_class:
            mock_class.return_value = mock_processor

            logger.info("ElevenLabs API mocked successfully")
            yield mock_processor

            logger.info("ElevenLabs API mock deactivated")


# Pytest fixtures for common test scenarios


def pytest_elevenlabs_mock_success():
    """Pytest fixture for successful ElevenLabs processing"""
    return MockApiConfiguration(
        enable_processing=True,
        failure_rate=0.0,
        cache_hit_rate=0.2,
        processing_delay_range=(0.1, 0.5),
    )


def pytest_elevenlabs_mock_failure():
    """Pytest fixture for failed ElevenLabs processing"""
    return MockApiConfiguration(
        enable_processing=True,
        failure_rate=0.8,  # 80% failure rate
        network_failure_rate=0.3,
        timeout_failure_rate=0.3,
        rate_limit_failure_rate=0.2,
    )


def pytest_elevenlabs_mock_cached():
    """Pytest fixture for cached ElevenLabs processing"""
    return MockApiConfiguration(
        enable_processing=True,
        failure_rate=0.0,
        cache_hit_rate=0.9,  # 90% cache hits
        processing_delay_range=(0.01, 0.05),
    )


# Utility functions for test setup


def create_test_audio_file(
    output_path: str,
    duration: float = 30.0,
    add_noise: bool = True,
    sample_rate: int = 48000,
) -> str:
    """Create a test audio file for mock processing"""
    t = np.linspace(0, duration, int(sample_rate * duration))

    # Generate voice-like signal
    voice_freq = 400 + 100 * np.sin(2 * np.pi * 3 * t)
    signal_data = 0.6 * np.sin(2 * np.pi * voice_freq)

    if add_noise:
        # Add realistic noise
        noise = 0.2 * np.random.normal(0, 1, len(t))
        signal_data += noise

    # Normalize
    signal_data = signal_data / np.max(np.abs(signal_data)) * 0.8

    # Save file
    wavfile.write(output_path, sample_rate, (signal_data * 32767).astype(np.int16))

    return output_path


def setup_mock_test_environment(temp_dir: Path, num_files: int = 5) -> List[str]:
    """Set up a test environment with multiple test audio files"""
    test_files = []

    for i in range(num_files):
        duration = np.random.uniform(10, 60)  # 10-60 seconds
        filename = temp_dir / f"test_audio_{i+1}_{duration:.0f}s.wav"

        create_test_audio_file(str(filename), duration, add_noise=True)
        test_files.append(str(filename))

    logger.info(f"Created {len(test_files)} test audio files in {temp_dir}")
    return test_files


# Example usage and testing


async def example_mock_usage():
    """Example of using the ElevenLabs mock system"""

    # Create configuration for testing
    test_config = MockApiConfiguration(
        failure_rate=0.1,  # 10% failure rate
        cache_hit_rate=0.3,  # 30% cache hits
        processing_delay_range=(0.1, 1.0),
        apply_noise_reduction=True,
    )

    # Use mock in context
    async with mock_elevenlabs_api(test_config) as mock_processor:
        # Create test audio
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            test_audio = create_test_audio_file(temp_file.name, duration=30.0)

        try:
            # Test processing
            output_file = temp_file.name.replace(".wav", "_processed.wav")

            result = await mock_processor.process_audio(
                test_audio, output_file, quality="STANDARD"
            )

            print(f"Processing result: {result}")
            print(f"Usage statistics: {mock_processor.get_usage_statistics()}")

            # Test multiple files for batch processing
            test_files = [test_audio] * 3  # Process same file 3 times
            for i, audio_file in enumerate(test_files):
                output = audio_file.replace(".wav", f"_batch_{i}.wav")
                batch_result = await mock_processor.process_audio(
                    audio_file, output, quality="DRAFT"
                )
                print(
                    f"Batch {i+1}: Success={batch_result.success}, Cache Hit={batch_result.cache_hit}"
                )

        finally:
            # Cleanup
            for file_path in [test_audio, output_file]:
                if os.path.exists(file_path):
                    os.unlink(file_path)


# Command line interface for testing


async def main():
    """Command line interface for testing mock system"""
    import argparse

    parser = argparse.ArgumentParser(description="ElevenLabs Mock System Test")
    parser.add_argument("--demo", action="store_true", help="Run demo of mock system")
    parser.add_argument(
        "--failure-rate", type=float, default=0.0, help="Simulate failure rate"
    )
    parser.add_argument("--cache-rate", type=float, default=0.3, help="Cache hit rate")
    parser.add_argument("--num-files", type=int, default=5, help="Number of test files")

    args = parser.parse_args()

    if args.demo:
        print("Running ElevenLabs mock system demo...")
        await example_mock_usage()
        print("Demo completed successfully!")
    else:
        # Interactive test
        config = MockApiConfiguration(
            failure_rate=args.failure_rate,
            cache_hit_rate=args.cache_rate,
            processing_delay_range=(0.1, 0.5),
        )

        with tempfile.TemporaryDirectory(prefix="mock_test_") as temp_dir:
            temp_path = Path(temp_dir)

            # Create test files
            test_files = setup_mock_test_environment(temp_path, args.num_files)

            async with mock_elevenlabs_api(config) as mock_processor:
                print(f"Testing with {len(test_files)} files...")

                results = []
                for i, audio_file in enumerate(test_files):
                    output_file = str(Path(audio_file).with_suffix(".processed.wav"))

                    result = await mock_processor.process_audio(
                        audio_file, output_file, quality="STANDARD"
                    )

                    results.append(result)
                    print(
                        f"File {i+1}: {'SUCCESS' if result.success else 'FAILED'} "
                        f"(${result.estimated_cost:.3f}, cache: {result.cache_hit})"
                    )

                # Summary
                successful = sum(1 for r in results if r.success)
                total_cost = sum(r.estimated_cost for r in results)
                cache_hits = sum(1 for r in results if r.cache_hit)

                print("\nTest Summary:")
                print(f"  Successful: {successful}/{len(results)}")
                print(f"  Total Cost: ${total_cost:.3f}")
                print(
                    f"  Cache Hits: {cache_hits}/{len(results)} ({cache_hits/len(results)*100:.1f}%)"
                )

                print("\nUsage Statistics:")
                stats = mock_processor.get_usage_statistics()
                for key, value in stats.items():
                    if key != "processing_history":
                        print(f"  {key}: {value}")


if __name__ == "__main__":
    import sys

    sys.exit(asyncio.run(main()))
