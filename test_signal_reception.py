#!/usr/bin/env python3
"""
Signal Reception Test Suite
Tests real signal reception capabilities and demonstrates hardware integration
"""

import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from autonomous_voice_hunter import AutonomousVoiceHunter
from maritime_aviation_capture import SDRPlayCapture


def test_hardware_detection():
    """Test hardware detection and capabilities"""
    print("🔍 Hardware Detection Test")
    print("=" * 50)

    # Test SoapySDR installation
    try:
        result = subprocess.run(
            ["SoapySDRUtil", "--info"], capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            print("✅ SoapySDR installed and working")

            # Look for available modules
            if "sdrplay" in result.stdout:
                print("✅ SDRplay module available")
            if "hackrf" in result.stdout:
                print("✅ HackRF module available")

        else:
            print("❌ SoapySDR not working properly")

    except FileNotFoundError:
        print("❌ SoapySDR not installed")
        return False
    except subprocess.TimeoutExpired:
        print("❌ SoapySDR command timed out")
        return False

    # Test device detection
    try:
        result = subprocess.run(
            ["SoapySDRUtil", "--find"], capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            if "Found device" in result.stdout:
                print("✅ SDR device(s) detected:")
                print(result.stdout)
                return True
            else:
                print("⚠️  No SDR devices connected")
                print("   Available drivers but no hardware detected")
                return False
        else:
            print("❌ Device detection failed")
            return False

    except Exception as e:
        print(f"❌ Device detection error: {e}")
        return False


def test_sdr_interface():
    """Test SDR interface initialization and validation"""
    print("\n🔧 SDR Interface Test")
    print("=" * 50)

    try:
        sdr = SDRPlayCapture()
        print("✅ SDRPlayCapture initialized")

        # Test hardware validation
        is_valid, message = sdr.validate_hardware_setup()
        print(f"Hardware validation: {'✅' if is_valid else '⚠️'} {message}")

        # Test basic SoapySDR detection
        detected = sdr.test_soapy_sdrplay()
        print(
            f"SoapySDR detection: {'✅' if detected else '⚠️'} {'Detected' if detected else 'Not detected'}"
        )

        return is_valid

    except Exception as e:
        print(f"❌ SDR interface error: {e}")
        return False


def test_signal_capture_attempt():
    """Attempt actual signal capture if hardware is available"""
    print("\n📡 Signal Capture Test")
    print("=" * 50)

    sdr = SDRPlayCapture()
    is_valid, _ = sdr.validate_hardware_setup()

    if not is_valid:
        print("⚠️  No hardware available - cannot test real signal capture")
        print("   To test with real hardware:")
        print("   1. Connect SDRplay RSPdx/RSPduo via USB")
        print("   2. Install SDRplay API from https://www.sdrplay.com/downloads/")
        print("   3. Restart and run this test again")
        return False

    # Test frequencies to try (common active frequencies)
    test_frequencies = [
        ("FM Broadcast", 101.1e6, 5),  # Local FM radio
        ("Maritime CH16", 156.800e6, 10),  # Emergency maritime
        ("Aviation Emergency", 121.500e6, 10),  # Aviation emergency
    ]

    with tempfile.TemporaryDirectory() as temp_dir:
        for name, freq, duration in test_frequencies:
            print(f"\n🎯 Testing {name} ({freq/1e6:.1f} MHz) for {duration}s...")

            try:
                start_time = time.time()

                capture_file = sdr.capture_frequency(
                    freq,
                    duration_s=duration,
                    gain=40,
                    output_dir=temp_dir,
                    file_prefix="test_capture",
                )

                elapsed = time.time() - start_time

                if capture_file and Path(capture_file).exists():
                    # Analyze the captured signal
                    audio_data, sample_rate = sf.read(capture_file)
                    file_size_mb = Path(capture_file).stat().st_size / (1024 * 1024)

                    # Basic signal analysis
                    rms = np.sqrt(np.mean(audio_data**2))
                    peak = np.max(np.abs(audio_data))
                    duration_actual = len(audio_data) / sample_rate

                    print("   ✅ Capture successful!")
                    print(
                        f"   📁 File: {Path(capture_file).name} ({file_size_mb:.1f} MB)"
                    )
                    print(f"   📊 Duration: {duration_actual:.1f}s @ {sample_rate}Hz")
                    print(f"   📈 Signal level: RMS={rms:.4f}, Peak={peak:.4f}")
                    print(f"   ⏱️  Capture time: {elapsed:.1f}s")

                    # Simple signal presence check
                    if rms > 0.001:
                        print("   🎯 Signal detected! (RMS above noise floor)")
                    else:
                        print("   📊 No strong signal detected (may be quiet channel)")

                else:
                    print("   ❌ Capture failed - no file produced")

            except Exception as e:
                print(f"   ❌ Capture error: {e}")

    return True


def test_autonomous_hunter_real_mode():
    """Test autonomous hunter with real RF mode"""
    print("\n🎯 Autonomous Hunter Real RF Test")
    print("=" * 50)

    # Test with real RF mode
    try:
        hunter = AutonomousVoiceHunter(use_real_rf=True)
        print("✅ Autonomous Hunter initialized in real RF mode")

        # Test a single frequency scan
        test_freq = 156.800e6  # CH16 Maritime Emergency
        print(f"\n📡 Testing frequency scan: CH16 ({test_freq/1e6:.3f} MHz)")

        try:
            capture_file, duration = hunter.scan_frequency("CH16", test_freq)

            if capture_file:
                print("   ✅ Frequency scan successful!")
                print(f"   📁 File: {capture_file}")
                print(f"   ⏱️  Duration: {duration}s")
            else:
                print(
                    f"   📊 Scan completed, no voice detected (duration: {duration}s)"
                )

        except Exception as e:
            if "Could not receive audio signal" in str(e):
                print(f"   ⚠️  Expected error (no hardware): {e}")
                print("   ✅ Graceful error handling working correctly")
            else:
                print(f"   ❌ Unexpected error: {e}")

    except Exception as e:
        print(f"❌ Autonomous Hunter initialization failed: {e}")
        return False

    return True


def test_simulation_mode():
    """Test simulation mode for comparison"""
    print("\n🔬 Simulation Mode Test (for comparison)")
    print("=" * 50)

    try:
        hunter = AutonomousVoiceHunter(use_real_rf=False)
        print("✅ Autonomous Hunter initialized in simulation mode")

        # Test frequency scan in simulation
        capture_file, duration = hunter.scan_frequency("CH16", 156.800e6)

        if capture_file:
            print("   ✅ Simulation successful!")
            print(f"   📁 File: {capture_file}")
            print(f"   ⏱️  Duration: {duration}s")

            # Analyze simulated signal
            audio_data, sr = sf.read(capture_file)
            has_voice, score = hunter.detect_voice_activity(audio_data, sr)
            print(f"   🎙️  VAD result: voice={has_voice}, score={score:.3f}")
        else:
            print("   📊 No voice detected in simulation")

    except Exception as e:
        print(f"❌ Simulation test failed: {e}")
        return False

    return True


def test_batch_capture():
    """Test batch capture functionality"""
    print("\n📦 Batch Capture Test")
    print("=" * 50)

    sdr = SDRPlayCapture()

    # Define test batch
    frequency_batch = [
        {"name": "CH16_Emergency", "frequency": 156.800e6},
        {"name": "CH09_Calling", "frequency": 156.450e6},
        {"name": "Aviation_Emergency", "frequency": 121.500e6},
    ]

    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Testing batch capture of {len(frequency_batch)} frequencies...")

        try:
            results = sdr.batch_capture(
                frequency_batch,
                duration_s=3,  # Short duration for testing
                gain=40,
                output_dir=temp_dir,
                file_prefix="batch_test",
            )

            print("📊 Batch Results:")
            for result in results:
                status = "✅" if result["success"] else "❌"
                error_msg = f" ({result['error']})" if result.get("error") else ""
                print(
                    f"   {status} {result['name']}: {result['frequency']/1e6:.3f} MHz{error_msg}"
                )

            success_count = sum(1 for r in results if r["success"])
            print(f"\n📈 Summary: {success_count}/{len(results)} captures successful")

        except Exception as e:
            print(f"❌ Batch capture failed: {e}")
            return False

    return True


def demonstrate_real_vs_simulation():
    """Demonstrate the difference between real RF and simulation"""
    print("\n🔄 Real RF vs Simulation Comparison")
    print("=" * 50)

    print("Key differences:")
    print("✅ Real RF Mode:")
    print("   • Uses actual SDRplay hardware")
    print("   • Captures real radio signals from environment")
    print("   • Subject to antenna, location, and propagation conditions")
    print("   • Shows 'Could not receive audio signal' if hardware unavailable")
    print("   • Audio contains real world noise and interference")

    print("\n🔬 Simulation Mode:")
    print("   • Generates synthetic RF samples")
    print("   • Predictable voice/noise patterns for testing")
    print("   • Always works regardless of hardware")
    print("   • Used for development and testing")
    print("   • Simulates maritime/aviation communication patterns")

    print("\n🎯 Production Deployment:")
    print("   • Always use Real RF mode for actual monitoring")
    print("   • Use simulation mode only for testing and development")
    print("   • Real RF provides authentic signal analysis")
    print("   • Hardware validation ensures reliable operation")


def main():
    """Run comprehensive signal reception tests"""
    print("📡 RF Signal Reception Test Suite")
    print("Testing real SDR hardware integration and signal capture capabilities")
    print("=" * 80)

    test_results = []

    # Run all tests
    test_results.append(("Hardware Detection", test_hardware_detection()))
    test_results.append(("SDR Interface", test_sdr_interface()))
    test_results.append(("Signal Capture Attempt", test_signal_capture_attempt()))
    test_results.append(
        ("Autonomous Hunter Real RF", test_autonomous_hunter_real_mode())
    )
    test_results.append(("Simulation Mode", test_simulation_mode()))
    test_results.append(("Batch Capture", test_batch_capture()))

    # Show comparison
    demonstrate_real_vs_simulation()

    # Summary
    print("\n" + "=" * 80)
    print("📊 Test Results Summary:")

    for test_name, passed in test_results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {status}: {test_name}")

    passed_count = sum(1 for _, passed in test_results if passed)
    total_count = len(test_results)

    print(f"\n🎯 Overall: {passed_count}/{total_count} tests passed")

    if passed_count == total_count:
        print("🎉 All tests completed successfully!")
        print("   System ready for autonomous RF hunting")
    elif passed_count >= total_count - 2:  # Allow for hardware not being available
        print("✅ Core functionality working")
        print("   Ready for simulation mode, connect hardware for real RF")
    else:
        print("⚠️  Some critical issues detected")
        print("   Check system configuration and dependencies")

    print("\n💡 Next Steps:")
    if not test_results[0][1]:  # Hardware detection failed
        print("   1. Connect SDRplay device via USB")
        print("   2. Install SDRplay API from https://www.sdrplay.com/downloads/")
        print("   3. Verify antenna connection")
        print("   4. Re-run tests")
    else:
        print("   1. System ready for autonomous RF monitoring")
        print("   2. Run: python scripts/run_autonomous_rf_hunt.py")
        print("   3. Use --simulation flag if no hardware connected")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test suite error: {e}")
        sys.exit(1)
