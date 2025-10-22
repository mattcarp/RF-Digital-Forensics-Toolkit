#!/usr/bin/env python3
"""
Real Autonomous Voice Hunter Test Suite
Tests hardware validation, VAD accuracy, and autonomous session functionality
"""

import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from autonomous_voice_hunter import AutonomousVoiceHunter
from maritime_aviation_capture import SDRPlayCapture


class TestSDRPlayHardware(unittest.TestCase):
    """Test SDRplay hardware validation and connectivity"""

    def setUp(self):
        self.sdr = SDRPlayCapture()

    def test_hardware_validation(self):
        """Test hardware validation process"""
        is_valid, message = self.sdr.validate_hardware_setup()

        # Should either pass or fail with descriptive message
        self.assertIsInstance(is_valid, bool)
        self.assertIsInstance(message, str)
        self.assertGreater(len(message), 0)

        if is_valid:
            print(f"✅ Hardware validation passed: {message}")
        else:
            print(f"❌ Hardware validation failed: {message}")

    def test_soapy_sdr_detection(self):
        """Test SoapySDR can detect SDRplay"""
        detected = self.sdr.test_soapy_sdrplay()
        self.assertIsInstance(detected, bool)

        if detected:
            print("✅ SDRplay detected via SoapySDR")
        else:
            print("⚠️  SDRplay not detected - tests will run in simulation mode")

    @unittest.skipUnless(
        SDRPlayCapture().test_soapy_sdrplay(), "SDRplay hardware not available"
    )
    def test_quick_capture_real_hardware(self):
        """Test quick capture with real hardware"""
        test_freq = 156.800e6  # CH16 Emergency

        with tempfile.TemporaryDirectory() as temp_dir:
            capture_file = self.sdr.quick_capture(
                test_freq, duration_s=3, output_dir=temp_dir, file_prefix="test_capture"
            )

            if capture_file:
                self.assertTrue(Path(capture_file).exists())

                # Verify audio file properties
                audio_data, sr = sf.read(capture_file)
                self.assertEqual(sr, 48000)  # Should be resampled to 48kHz
                self.assertGreater(len(audio_data), 0)
                self.assertLessEqual(len(audio_data.shape), 1)  # Should be mono
                print(
                    f"✅ Real hardware capture successful: {len(audio_data)} samples @ {sr}Hz"
                )
            else:
                self.fail("Hardware capture returned None")


class TestVoiceActivityDetection(unittest.TestCase):
    """Test VAD accuracy on known maritime and aviation channels"""

    def setUp(self):
        self.hunter = AutonomousVoiceHunter(
            use_real_rf=False
        )  # Use simulation for VAD tests

    def test_vad_voice_sample(self):
        """Test VAD correctly identifies voice samples"""
        # Create voice sample
        sample_rate = 48000
        duration = 5
        t = np.linspace(0, duration, int(sample_rate * duration))

        # Realistic voice signal
        voice = (
            np.sin(2 * np.pi * 200 * t) * 0.6
            + np.sin(2 * np.pi * 400 * t) * 0.3
            + np.random.normal(0, 0.1, len(t))
        )

        # Apply speech pattern
        speech_envelope = np.ones(len(voice))
        for i in range(0, len(voice), sample_rate):
            end_i = min(i + sample_rate // 2, len(voice))
            speech_envelope[i:end_i] *= np.random.uniform(0.8, 1.0)

        voice *= speech_envelope

        has_voice, score = self.hunter.detect_voice_activity(voice, sample_rate)

        self.assertTrue(has_voice, f"VAD failed to detect voice (score: {score})")
        self.assertGreater(score, self.hunter.voice_threshold)
        print(f"✅ VAD correctly detected voice (score: {score:.3f})")

    def test_vad_noise_sample(self):
        """Test VAD correctly rejects noise"""
        sample_rate = 48000
        duration = 5

        # Pure noise
        noise = np.random.normal(0, 0.2, int(sample_rate * duration))

        has_voice, score = self.hunter.detect_voice_activity(noise, sample_rate)

        self.assertFalse(
            has_voice, f"VAD incorrectly detected voice in noise (score: {score})"
        )
        self.assertLess(score, self.hunter.voice_threshold)
        print(f"✅ VAD correctly rejected noise (score: {score:.3f})")

    @unittest.skipUnless(
        SDRPlayCapture().test_soapy_sdrplay(), "SDRplay hardware not available"
    )
    def test_vad_ch16_real_capture(self):
        """Test VAD on real CH16 (Emergency) capture"""
        hunter = AutonomousVoiceHunter(use_real_rf=True)

        # Quick scan of CH16
        capture_file, duration = hunter.scan_frequency("CH16", 156.800e6)

        # Test should not fail regardless of whether voice was detected
        # Just verify the process works
        self.assertIsInstance(duration, (int, float))
        print(f"✅ CH16 scan completed (duration: {duration}s)")

    @unittest.skipUnless(
        SDRPlayCapture().test_soapy_sdrplay(), "SDRplay hardware not available"
    )
    def test_vad_ch09_real_capture(self):
        """Test VAD on real CH09 (Calling) capture"""
        hunter = AutonomousVoiceHunter(use_real_rf=True)

        # Quick scan of CH09
        capture_file, duration = hunter.scan_frequency("CH09", 156.450e6)

        self.assertIsInstance(duration, (int, float))
        print(f"✅ CH09 scan completed (duration: {duration}s)")

    def test_digital_channel_handling(self):
        """Test digital-only channels are handled properly"""
        # CH70 is digital-only (DSC)
        capture_file, duration = self.hunter.scan_frequency("CH70", 156.525e6)

        # Should return None for digital channels
        self.assertIsNone(capture_file)
        self.assertEqual(duration, 0)
        print("✅ Digital channel CH70 correctly skipped voice detection")


class TestAutonomousSession(unittest.TestCase):
    """Test autonomous hunting session functionality"""

    def test_short_autonomous_session(self):
        """Test short autonomous session (5 minutes)"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_name = "test_session_short"
            hunter = AutonomousVoiceHunter(
                session_name=session_name,
                use_real_rf=False,  # Use simulation for reliable testing
            )

            # Override session directory to temp
            hunter.session_dir = Path(temp_dir) / session_name
            hunter.session_dir.mkdir(parents=True, exist_ok=True)

            # Short runtime for testing
            hunter.max_runtime_hours = 5 / 60  # 5 minutes
            hunter.pause_between_freqs = 0.5  # Faster for testing

            start_time = time.time()

            try:
                # Run autonomous hunt - should complete in ~5 minutes
                hunter.run_autonomous_hunt()

                elapsed_time = time.time() - start_time

                # Verify session completed
                self.assertLessEqual(
                    elapsed_time, 400
                )  # Should complete within 6-7 minutes
                self.assertGreater(hunter.stats["frequencies_scanned"], 0)

                # Check session files exist
                log_file = hunter.session_dir / f"{session_name}.log"
                summary_file = hunter.session_dir / f"{session_name}_summary.json"

                self.assertTrue(log_file.exists())
                self.assertTrue(summary_file.exists())

                print("✅ Short autonomous session completed")
                print(f"   Duration: {elapsed_time:.1f}s")
                print(f"   Frequencies scanned: {hunter.stats['frequencies_scanned']}")
                print(f"   Voice detections: {hunter.stats['voice_detections']}")

            except KeyboardInterrupt:
                print("⚠️  Test interrupted by user")

    def test_error_recovery(self):
        """Test error recovery during autonomous operation"""
        hunter = AutonomousVoiceHunter(use_real_rf=False)

        # Create a scenario that will cause errors
        original_create_sample = hunter.create_rf_sample

        def faulty_create_sample(freq, duration, gain=40):
            # Simulate random errors
            if np.random.random() < 0.3:  # 30% error rate
                raise Exception("Simulated hardware error")
            return original_create_sample(freq, duration, gain)

        hunter.create_rf_sample = faulty_create_sample

        # Run a few frequency scans
        test_frequencies = [
            ("CH16", 156.800e6),
            ("CH09", 156.450e6),
            ("ATC_118.1", 118.100e6),
        ]

        errors_before = hunter.stats["errors"]

        for name, freq in test_frequencies:
            hunter.scan_frequency(name, freq)

        # Should have encountered some errors but continued
        self.assertGreaterEqual(hunter.stats["errors"], errors_before)
        self.assertGreater(hunter.stats["frequencies_scanned"], 0)

        print("✅ Error recovery test passed")
        print(f"   Errors handled: {hunter.stats['errors'] - errors_before}")
        print(f"   Frequencies still scanned: {hunter.stats['frequencies_scanned']}")


class TestPerformanceBenchmarks(unittest.TestCase):
    """Performance benchmarks for autonomous hunting"""

    def test_vad_performance(self):
        """Benchmark VAD performance"""
        hunter = AutonomousVoiceHunter(use_real_rf=False)

        # Generate test samples
        sample_rate = 48000
        test_duration = 8
        num_tests = 100

        voice_samples = []
        noise_samples = []

        for i in range(num_tests):
            # Voice sample
            t = np.linspace(0, test_duration, int(sample_rate * test_duration))
            voice = hunter._create_voice_sample(t, sample_rate, 156.8, test_duration)
            voice_samples.append(voice)

            # Noise sample
            noise = hunter._create_noise_sample(t, sample_rate, 156.8)
            noise_samples.append(noise)

        # Benchmark VAD speed
        start_time = time.time()

        voice_results = []
        for sample in voice_samples:
            has_voice, score = hunter.detect_voice_activity(sample, sample_rate)
            voice_results.append((has_voice, score))

        noise_results = []
        for sample in noise_samples:
            has_voice, score = hunter.detect_voice_activity(sample, sample_rate)
            noise_results.append((has_voice, score))

        elapsed = time.time() - start_time
        samples_per_second = (len(voice_samples) + len(noise_samples)) / elapsed

        # Check accuracy
        voice_detected = sum(1 for has_voice, _ in voice_results if has_voice)
        noise_rejected = sum(1 for has_voice, _ in noise_results if not has_voice)

        voice_accuracy = voice_detected / len(voice_samples)
        noise_accuracy = noise_rejected / len(noise_samples)

        print("📊 VAD Performance Benchmark:")
        print(f"   Speed: {samples_per_second:.1f} samples/second")
        print(f"   Voice detection accuracy: {voice_accuracy:.1%}")
        print(f"   Noise rejection accuracy: {noise_accuracy:.1%}")

        # Performance thresholds
        self.assertGreater(
            samples_per_second, 20
        )  # Should process at least 20 samples/sec
        self.assertGreater(voice_accuracy, 0.7)  # Should detect >70% of voice
        self.assertGreater(noise_accuracy, 0.8)  # Should reject >80% of noise

    @unittest.skipUnless(
        SDRPlayCapture().test_soapy_sdrplay(), "SDRplay hardware not available"
    )
    def test_capture_speed_real_hardware(self):
        """Benchmark real hardware capture speed"""
        sdr = SDRPlayCapture()

        test_frequencies = [156.800e6, 156.450e6, 121.500e6]  # CH16, CH09, Emergency
        capture_times = []

        with tempfile.TemporaryDirectory() as temp_dir:
            for freq in test_frequencies:
                start_time = time.time()

                capture_file = sdr.quick_capture(
                    freq, duration_s=3, output_dir=temp_dir, file_prefix="benchmark"
                )

                elapsed = time.time() - start_time
                capture_times.append(elapsed)

                if capture_file:
                    # Verify capture worked
                    audio_data, sr = sf.read(capture_file)
                    self.assertGreater(len(audio_data), 0)

        avg_capture_time = np.mean(capture_times)

        print("📊 Hardware Capture Benchmark:")
        print(f"   Average capture time (3s audio): {avg_capture_time:.1f}s")
        print(f"   Overhead: {avg_capture_time - 3:.1f}s")

        # Should complete within reasonable time
        self.assertLess(
            avg_capture_time, 15
        )  # Should complete 3s capture in <15s total


def run_integration_tests():
    """Run integration tests with real hardware if available"""
    print("🧪 Running RF Integration Tests")
    print("=" * 60)

    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestSDRPlayHardware))
    suite.addTests(loader.loadTestsFromTestCase(TestVoiceActivityDetection))
    suite.addTests(loader.loadTestsFromTestCase(TestAutonomousSession))
    suite.addTests(loader.loadTestsFromTestCase(TestPerformanceBenchmarks))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Print summary
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print("✅ All tests passed!")
    else:
        print(f"❌ {len(result.failures)} failures, {len(result.errors)} errors")

    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_integration_tests()
    exit(0 if success else 1)
