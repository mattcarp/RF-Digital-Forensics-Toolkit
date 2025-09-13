#!/usr/bin/env python3
"""
Simple SDRplay Test using System Commands
Test your SDRplay RSPdx-R2 (Serial: 2403090170) with Kenneth
"""

import subprocess
import sys
from datetime import datetime

def test_sdrplay_detection():
    """Test if SDRplay is detected by SoapySDRUtil"""
    print("🔍 Testing SDRplay Detection...")

    try:
        result = subprocess.run(['SoapySDRUtil', '--find'],
                              capture_output=True, text=True, timeout=10)

        if result.returncode == 0:
            output = result.stdout
            print("✅ SoapySDRUtil Output:")
            print(output)

            if 'sdrplay' in output.lower() and '2403090170' in output:
                print("🎯 SDRplay RSPdx-R2 detected successfully!")
                return True
            else:
                print("❌ SDRplay not found in output")
                return False
        else:
            print(f"❌ SoapySDRUtil failed: {result.stderr}")
            return False

    except subprocess.TimeoutExpired:
        print("❌ SoapySDRUtil timeout")
        return False
    except FileNotFoundError:
        print("❌ SoapySDRUtil not found - install SoapySDR")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_sdrplay_info():
    """Get detailed SDRplay information"""
    print("\n📡 Getting SDRplay Device Information...")

    try:
        result = subprocess.run(['SoapySDRUtil', '--probe=driver=sdrplay'],
                              capture_output=True, text=True, timeout=15)

        if result.returncode == 0:
            print("✅ Device Probe Successful:")
            print(result.stdout[:1000])  # First 1000 chars
            return True
        else:
            print(f"❌ Probe failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ Probe error: {e}")
        return False

def create_kenneth_sdrplay_config():
    """Create Kenneth SDRplay configuration"""
    print("\n⚙️ Creating Kenneth SDRplay Configuration...")

    config = {
        "device": "SDRplay RSPdx-R2",
        "serial": "2403090170",
        "malta_frequencies": {
            "marine_emergency": {
                "freq": 156.8e6,
                "name": "Marine CH16",
                "mode": "NFM",
                "priority": "critical"
            },
            "aviation_emergency": {
                "freq": 121.5e6,
                "name": "Aviation Guard",
                "mode": "AM",
                "priority": "critical"
            },
            "malta_atis": {
                "freq": 118.275e6,
                "name": "Malta ATIS",
                "mode": "AM",
                "priority": "medium"
            },
            "coast_guard": {
                "freq": 156.525e6,
                "name": "DSC Channel 70",
                "mode": "DSC",
                "priority": "high"
            },
            "ais_a": {
                "freq": 161.975e6,
                "name": "AIS Channel A",
                "mode": "GMSK",
                "priority": "medium"
            },
            "ais_b": {
                "freq": 162.025e6,
                "name": "AIS Channel B",
                "mode": "GMSK",
                "priority": "medium"
            }
        },
        "default_settings": {
            "sample_rate": 2e6,
            "gain": 32,
            "bandwidth": 200e3
        }
    }

    try:
        import json
        with open("kenneth_sdrplay_config.json", "w") as f:
            json.dump(config, f, indent=2)
        print("✅ Configuration saved to: kenneth_sdrplay_config.json")
        return True
    except Exception as e:
        print(f"❌ Config creation failed: {e}")
        return False

def main():
    """Main test sequence"""
    print("🇲🇹 Kenneth SDRplay Hardware Integration Test")
    print("=" * 60)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Device: SDRplay RSPdx-R2 (Serial: 2403090170)")
    print(f"Location: Malta RF Digital Forensics Toolkit")
    print("=" * 60)

    success_count = 0

    # Test 1: Detection
    if test_sdrplay_detection():
        success_count += 1

    # Test 2: Device info
    if test_sdrplay_info():
        success_count += 1

    # Test 3: Configuration
    if create_kenneth_sdrplay_config():
        success_count += 1

    print("\n" + "=" * 60)
    print(f"🎯 Test Results: {success_count}/3 tests passed")

    if success_count == 3:
        print("✅ SDRplay RSPdx-R2 ready for Kenneth integration!")
        print("🚀 Next steps:")
        print("  1. Install Python SoapySDR bindings")
        print("  2. Connect to Kenneth WebSDR frontend")
        print("  3. Start live RF monitoring")
    else:
        print("❌ Some tests failed - check SDRplay installation")

    print("=" * 60)

if __name__ == "__main__":
    main()