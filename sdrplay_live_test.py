#!/usr/bin/env python3
"""
Live SDRplay Test Interface
Test real SDRplay RSPdx-R2 hardware with Kenneth system
"""

from datetime import datetime

import numpy as np


def test_sdrplay_basic():
    """Basic SDRplay connection test"""
    try:
        import SoapySDR
        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        print("🔍 Detecting SDRplay devices...")
        devices = SoapySDR.Device.enumerate()
        print(f"Found {len(devices)} device(s)")

        for i, device in enumerate(devices):
            print(f"  Device {i}: {device}")

        # Connect to SDRplay
        sdr = SoapySDR.Device({"driver": "sdrplay"})
        print("✅ SDRplay connected successfully!")

        # Get device info
        print("\n📡 Device Info:")
        print(f"  Hardware: {sdr.getHardwareInfo()}")
        print(f"  Driver: {sdr.getDriverKey()}")

        # Get available sample rates
        sample_rates = sdr.listSampleRates(SOAPY_SDR_RX, 0)
        print(f"  Sample Rates: {sample_rates[:5]}... ({len(sample_rates)} total)")

        # Get available gains
        gain_range = sdr.getGainRange(SOAPY_SDR_RX, 0)
        print(f"  Gain Range: {gain_range[0]} to {gain_range[1]} dB")

        # Get frequency range
        freq_range = sdr.getFrequencyRange(SOAPY_SDR_RX, 0)
        print(
            f"  Frequency Range: {freq_range[0]/1e6:.1f} to {freq_range[1]/1e6:.1f} MHz"
        )

        return sdr

    except ImportError:
        print("❌ SoapySDR not installed. Run: pip install SoapySDR")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def test_malta_marine_ch16(sdr):
    """Test Marine Channel 16 (156.8 MHz) - Malta emergency frequency"""
    if not sdr:
        return

    try:
        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        print("\n🚢 Testing Malta Marine Channel 16 (156.8 MHz)")

        # Configure for Marine CH16
        freq = 156.8e6  # 156.8 MHz
        sample_rate = 2e6  # 2 MSPS
        gain = 32  # 32 dB

        print(f"  Frequency: {freq/1e6} MHz")
        print(f"  Sample Rate: {sample_rate/1e6} MSPS")
        print(f"  Gain: {gain} dB")

        # Set parameters
        sdr.setSampleRate(SOAPY_SDR_RX, 0, sample_rate)
        sdr.setFrequency(SOAPY_SDR_RX, 0, freq)
        sdr.setGain(SOAPY_SDR_RX, 0, gain)

        # Verify settings
        actual_freq = sdr.getFrequency(SOAPY_SDR_RX, 0)
        actual_rate = sdr.getSampleRate(SOAPY_SDR_RX, 0)
        actual_gain = sdr.getGain(SOAPY_SDR_RX, 0)

        print(f"  ✅ Set Frequency: {actual_freq/1e6:.3f} MHz")
        print(f"  ✅ Set Sample Rate: {actual_rate/1e6:.1f} MSPS")
        print(f"  ✅ Set Gain: {actual_gain:.1f} dB")

        # Create receive stream
        rx_stream = sdr.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
        sdr.activateStream(rx_stream)

        print("  📡 Collecting samples...")

        # Collect some samples
        samples = np.array([0] * 1024, np.complex64)
        sr = sdr.readStream(rx_stream, [samples], len(samples))

        if sr.ret > 0:
            print(f"  ✅ Received {sr.ret} samples")

            # Basic signal analysis
            power = np.mean(np.abs(samples) ** 2)
            peak = np.max(np.abs(samples))

            print(f"  📊 Signal Power: {10*np.log10(power):.1f} dBFS")
            print(f"  📊 Peak Amplitude: {peak:.3f}")

            # Check for activity (basic threshold)
            threshold = 0.01  # Adjust based on environment
            if power > threshold:
                print("  🎯 SIGNAL DETECTED on Marine CH16!")
            else:
                print("  📻 Channel quiet (no strong signals)")
        else:
            print(f"  ❌ Read error: {sr.ret}")

        # Cleanup
        sdr.deactivateStream(rx_stream)
        sdr.closeStream(rx_stream)

    except Exception as e:
        print(f"  ❌ Marine CH16 test failed: {e}")


def test_malta_aviation_guard(sdr):
    """Test Aviation Guard frequency (121.5 MHz)"""
    if not sdr:
        return

    try:
        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        print("\n✈️ Testing Malta Aviation Guard (121.5 MHz)")

        # Configure for Aviation Guard
        freq = 121.5e6  # 121.5 MHz
        sdr.setFrequency(SOAPY_SDR_RX, 0, freq)

        actual_freq = sdr.getFrequency(SOAPY_SDR_RX, 0)
        print(f"  ✅ Tuned to: {actual_freq/1e6:.3f} MHz")

        # Quick sample collection
        rx_stream = sdr.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
        sdr.activateStream(rx_stream)

        samples = np.array([0] * 1024, np.complex64)
        sr = sdr.readStream(rx_stream, [samples], len(samples))

        if sr.ret > 0:
            power = np.mean(np.abs(samples) ** 2)
            print(f"  📊 Signal Power: {10*np.log10(power):.1f} dBFS")

            if power > 0.01:
                print("  🎯 Aviation activity detected!")
            else:
                print("  📻 Aviation frequency quiet")

        sdr.deactivateStream(rx_stream)
        sdr.closeStream(rx_stream)

    except Exception as e:
        print(f"  ❌ Aviation test failed: {e}")


def main():
    """Main test sequence"""
    print("🇲🇹 Kenneth SDRplay Live Hardware Test")
    print("=" * 50)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("Location: Malta RF Digital Forensics Toolkit")

    # Test basic connection
    sdr = test_sdrplay_basic()

    if sdr:
        # Test Malta emergency frequencies
        test_malta_marine_ch16(sdr)
        test_malta_aviation_guard(sdr)

        print("\n✅ SDRplay hardware tests completed!")
        print("🎯 Ready for Kenneth integration!")
    else:
        print("\n❌ SDRplay hardware not available")
        print("💡 Check: SoapySDR installation, device connection, drivers")

    print("=" * 50)


if __name__ == "__main__":
    main()
