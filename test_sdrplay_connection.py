#!/usr/bin/env python3
"""
Test SDRPlay RSPdx Connection
Simple script to verify SDRPlay is connected and working
"""

import sys
import time
import numpy as np

def test_soapy_sdr():
    """Test SDRPlay using SoapySDR"""
    try:
        import SoapySDR
        from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32
        
        print("✅ SoapySDR imported successfully")
        
        # Enumerate devices
        print("\n🔍 Searching for SDR devices...")
        results = SoapySDR.Device.enumerate()
        
        if not results:
            print("❌ No SDR devices found")
            print("\n💡 Troubleshooting tips:")
            print("  1. Make sure SDRPlay is connected via USB")
            print("  2. Install SDRPlay API: https://www.sdrplay.com/downloads/")
            print("  3. Install SoapySDRPlay module")
            return False
        
        print(f"\n📡 Found {len(results)} device(s):")
        for i, result in enumerate(results):
            print(f"\nDevice {i}:")
            for key, value in result.items():
                print(f"  {key}: {value}")
        
        # Try to connect to SDRPlay
        sdrplay_found = False
        for result in results:
            if 'driver' in result and 'sdrplay' in result['driver'].lower():
                sdrplay_found = True
                break
            if 'label' in result and 'sdrplay' in result['label'].lower():
                sdrplay_found = True
                break
                
        if sdrplay_found:
            print("\n✅ SDRPlay device detected!")
            
            # Try to create device
            args = dict(driver="sdrplay")
            device = SoapySDR.Device(args)
            
            # Get device info
            print("\n📊 Device Information:")
            print(f"  Hardware: {device.getHardwareKey()}")
            print(f"  Driver: {device.getDriverKey()}")
            print(f"  Serial: {device.getHardwareInfo().get('serial', 'N/A')}")
            
            # Get frequency range
            freq_ranges = device.getFrequencyRange(SOAPY_SDR_RX, 0)
            if freq_ranges:
                print(f"\n📻 Frequency Range:")
                for fr in freq_ranges:
                    print(f"  {fr.minimum()/1e6:.1f} - {fr.maximum()/1e6:.1f} MHz")
            
            # Get sample rates
            sample_rates = device.listSampleRates(SOAPY_SDR_RX, 0)
            if sample_rates:
                print(f"\n⚡ Sample Rates:")
                for sr in sample_rates[:5]:  # Show first 5
                    print(f"  {sr/1e6:.1f} MS/s")
            
            # Get gain ranges
            print(f"\n🎚️ Available Gains:")
            gain_names = device.listGains(SOAPY_SDR_RX, 0)
            for gain_name in gain_names:
                gain_range = device.getGainRange(SOAPY_SDR_RX, 0, gain_name)
                print(f"  {gain_name}: {gain_range.minimum()} - {gain_range.maximum()} dB")
            
            print("\n✅ SDRPlay RSPdx is ready to use!")
            return True
            
        else:
            print("\n⚠️ SDR device found but it's not an SDRPlay")
            return False
            
    except ImportError as e:
        print(f"❌ SoapySDR not installed: {e}")
        print("\n💡 Install with:")
        print("  pip install soapysdr")
        print("  brew install soapysdr soapysdrplay")
        return False
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_rtlsdr():
    """Test if RTL-SDR drivers work (fallback)"""
    try:
        import rtlsdr
        print("\n📡 Testing RTL-SDR compatibility mode...")
        
        # This might work if SDRPlay has RTL-SDR compatibility
        sdr = rtlsdr.RtlSdr()
        print(f"✅ RTL-SDR mode available")
        print(f"  Center freq: {sdr.center_freq/1e6:.3f} MHz")
        print(f"  Sample rate: {sdr.sample_rate/1e6:.1f} MS/s")
        sdr.close()
        return True
        
    except ImportError:
        print("ℹ️ pyrtlsdr not installed (optional)")
        return False
    except Exception as e:
        print(f"ℹ️ RTL-SDR mode not available: {e}")
        return False


def test_direct_capture():
    """Test direct IQ capture"""
    try:
        import SoapySDR
        from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32
        
        print("\n🎯 Testing direct IQ capture...")
        
        # Create device
        args = dict(driver="sdrplay")
        device = SoapySDR.Device(args)
        
        # Configure
        sample_rate = 2e6
        frequency = 100e6  # FM broadcast band
        
        device.setSampleRate(SOAPY_SDR_RX, 0, sample_rate)
        device.setFrequency(SOAPY_SDR_RX, 0, frequency)
        
        # Setup stream
        stream = device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
        device.activateStream(stream)
        
        print(f"  Capturing at {frequency/1e6} MHz...")
        
        # Capture samples
        buffer_size = 1024
        buff = np.zeros(buffer_size, dtype=np.complex64)
        
        for i in range(5):
            sr = device.readStream(stream, [buff], buffer_size)
            if sr.ret > 0:
                power = np.mean(np.abs(buff[:sr.ret])**2)
                power_dbm = 10 * np.log10(power + 1e-10)
                print(f"  Sample {i+1}: {sr.ret} samples, Power: {power_dbm:.1f} dBm")
        
        # Cleanup
        device.deactivateStream(stream)
        device.closeStream(stream)
        
        print("✅ IQ capture successful!")
        return True
        
    except Exception as e:
        print(f"❌ Capture failed: {e}")
        return False


def main():
    print("=" * 60)
    print("🔧 SDRPlay RSPdx Connection Test")
    print("=" * 60)
    
    # Test SoapySDR
    soapy_ok = test_soapy_sdr()
    
    if soapy_ok:
        # Test capture
        test_direct_capture()
    
    # Test RTL-SDR compatibility
    test_rtlsdr()
    
    print("\n" + "=" * 60)
    if soapy_ok:
        print("✅ SDRPlay is ready for Kenneth RF Forensics!")
        print("\nNext steps:")
        print("1. Run: python3 sdrplay_realtime.py")
        print("2. Open the modern dashboard")
        print("3. Start monitoring Malta frequencies")
    else:
        print("❌ SDRPlay setup needs attention")
        print("\nTroubleshooting:")
        print("1. Check USB connection")
        print("2. Install SDRPlay API from sdrplay.com")
        print("3. Run: brew install soapysdr soapysdrplay")


if __name__ == "__main__":
    main()
