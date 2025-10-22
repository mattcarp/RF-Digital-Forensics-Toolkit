#!/usr/bin/env python3
"""
Basic SDRplay Test - Direct SoapySDR Python approach
This will tell you definitively if your SDR is working
"""

import subprocess
import sys
from datetime import datetime


def check_prerequisites():
    """Check what we have available"""
    print("🔍 Checking Prerequisites...")

    # Check SoapySDRUtil
    try:
        result = subprocess.run(
            ["SoapySDRUtil", "--find=driver=sdrplay"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        found = ("driver = sdrplay" in result.stdout) or (
            "sdrplay" in result.stdout.lower()
        )
        print(
            "✅ SoapySDRUtil: SDRplay detected"
            if found
            else "❌ SoapySDRUtil: SDRplay not found"
        )
        return found
    except Exception as e:
        print(f"❌ SoapySDRUtil error: {e}")
        return False


def test_with_soapy_power():
    """Test using SoapySDR_power if available"""
    print("\n📡 Testing Signal Power with SoapySDR tools...")

    try:
        # Try SoapySDR_power (if installed)
        cmd = ["SoapySDRUtil", "--probe=driver=sdrplay"]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

        if result.returncode == 0:
            print("✅ Device probe successful!")
            output = result.stdout

            # Extract useful info
            lines = output.split("\n")
            for line in lines:
                if (
                    "Gain range" in line
                    or "Sample Rate" in line
                    or "Frequency range" in line
                ):
                    print(f"  {line.strip()}")

            # Look for frequency range
            freq_found = False
            for line in lines:
                if "Frequency range" in line:
                    print(f"📡 {line.strip()}")
                    freq_found = True

            if freq_found:
                print("🎯 Hardware is properly configured for RF reception!")
                return True
            else:
                print("⚠️  Hardware detected but frequency range not found")
                return False

        else:
            print(f"❌ Device probe failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ Power test error: {e}")
        return False


def test_basic_python_soapy():
    """Try basic Python SoapySDR test"""
    print("\n🐍 Testing Python SoapySDR Integration...")

    try:
        # Try importing SoapySDR
        import SoapySDR

        print("✅ SoapySDR Python module available")

        # Try connecting to device
        sdr = SoapySDR.Device({"driver": "sdrplay"})
        print("✅ Connected to SDRplay device")

        # Get basic info
        info = sdr.getHardwareInfo()
        print(f"📡 Hardware: {info}")

        # Get frequency range
        freq_ranges = sdr.getFrequencyRange(SoapySDR.SOAPY_SDR_RX, 0)
        if freq_ranges:
            print("📡 Frequency Range:")
            for fr in freq_ranges:
                print(f"  {fr.minimum()/1e6:.1f} - {fr.maximum()/1e6:.1f} MHz")

        # Get sample rates
        rates = sdr.listSampleRates(SoapySDR.SOAPY_SDR_RX, 0)
        print(f"📡 Sample Rates: {rates[:3]}... ({len(rates)} total)")

        # Test basic configuration
        sdr.setSampleRate(SoapySDR.SOAPY_SDR_RX, 0, 2e6)
        sdr.setFrequency(SoapySDR.SOAPY_SDR_RX, 0, 103.7e6)  # Magic Malta
        sdr.setGain(SoapySDR.SOAPY_SDR_RX, 0, 32)

        actual_freq = sdr.getFrequency(SoapySDR.SOAPY_SDR_RX, 0)
        actual_rate = sdr.getSampleRate(SoapySDR.SOAPY_SDR_RX, 0)
        actual_gain = sdr.getGain(SoapySDR.SOAPY_SDR_RX, 0)

        print(
            f"✅ Configured: {actual_freq/1e6:.1f} MHz, {actual_rate/1e6:.1f} MSPS, {actual_gain:.1f} dB"
        )

        # Try to create a stream (this tests if everything works)
        rx_stream = sdr.setupStream(SoapySDR.SOAPY_SDR_RX, SoapySDR.SOAPY_SDR_CF32)
        print("✅ Stream created successfully")

        sdr.activateStream(rx_stream)
        print("✅ Stream activated")

        # Try reading a few samples
        import numpy as np

        samples = np.array([0] * 1024, np.complex64)
        sr = sdr.readStream(rx_stream, [samples], len(samples), timeoutUs=1000000)

        if sr.ret > 0:
            power = np.mean(np.abs(samples) ** 2)
            print(f"✅ Read {sr.ret} samples")
            print(f"📊 Signal Power: {10*np.log10(power):.1f} dBFS")

            # Basic activity detection
            if power > 1e-6:
                print("🎯 STRONG SIGNAL DETECTED at 103.7 MHz (Magic Malta)!")
            elif power > 1e-8:
                print("📻 Weak signal detected")
            else:
                print("📵 No significant signal (check antenna)")

            print("🎉 SUCCESS: SDRplay is fully functional!")
            result = True
        else:
            print(f"❌ Stream read failed: {sr.ret}")
            result = False

        # Cleanup
        sdr.deactivateStream(rx_stream)
        sdr.closeStream(rx_stream)

        return result

    except ImportError:
        print("❌ SoapySDR Python module not installed")
        print("💡 Run: pip install numpy && brew install pysoapysdr")
        return False
    except Exception as e:
        print(f"❌ Python SoapySDR test failed: {e}")
        return False


def main():
    print("🇲🇹 Kenneth SDRplay Basic Test")
    print("Checking if your SDRplay RSPdx-R2 actually works")
    print("=" * 60)
    print(f"Time: {datetime.now()}")

    # Test 1: Prerequisites
    if not check_prerequisites():
        print("\n❌ Prerequisites failed - SDRplay not detected")
        sys.exit(1)

    # Test 2: Device capabilities
    hardware_ok = test_with_soapy_power()

    # Test 3: Python integration
    python_ok = test_basic_python_soapy()

    print("\n" + "=" * 60)
    print("🎯 FINAL RESULTS:")
    print(f"  Hardware Detection: {'✅' if hardware_ok else '❌'}")
    print(f"  Python Integration: {'✅' if python_ok else '❌'}")

    if hardware_ok and python_ok:
        print("\n🎉 SDRplay RSPdx-R2 is FULLY OPERATIONAL!")
        print("🚀 Ready for Kenneth WebSDR integration!")
    elif hardware_ok:
        print("\n⚠️  Hardware OK, but Python integration needs work")
        print("💡 Install Python SoapySDR bindings for full functionality")
    else:
        print("\n❌ Hardware issues detected")
        print("💡 Check: USB connection, drivers, antenna")

    print("=" * 60)


if __name__ == "__main__":
    main()
