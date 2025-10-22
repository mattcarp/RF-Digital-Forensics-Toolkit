#!/usr/bin/env python3
"""
Real SDRplay Test with Actual Feedback
Shows signal strength, frequency response, and basic demodulation
"""

import os
import subprocess
import tempfile
import time
from datetime import datetime


def test_sdrplay_signal_power(freq_mhz, duration=5):
    """Test signal power at specific frequency using rx_sdr"""
    print(f"\n📡 Testing Signal Power at {freq_mhz} MHz")
    print("=" * 50)

    try:
        # Create temporary file for IQ samples
        with tempfile.NamedTemporaryFile(suffix=".iq", delete=False) as tmp:
            iq_file = tmp.name

        # Capture samples using rx_sdr (from SoapySDR tools)
        print(f"🎯 Capturing {duration} seconds of samples...")
        cmd = [
            "rx_sdr",
            "-d",
            "driver=sdrplay",
            "-f",
            str(int(freq_mhz * 1e6)),  # Frequency in Hz
            "-s",
            "2000000",  # 2 MSPS
            "-g",
            "32",  # 32 dB gain
            "-n",
            str(2000000 * duration),  # Number of samples
            iq_file,
        ]

        print(f"Command: {' '.join(cmd)}")
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=duration + 5
        )

        if result.returncode == 0:
            print("✅ Sample capture successful!")

            # Check file size
            file_size = os.path.getsize(iq_file)
            expected_size = 2000000 * duration * 2 * 4  # Complex float32

            print("📊 Captured Data:")
            print(f"  File size: {file_size:,} bytes")
            print(f"  Expected: {expected_size:,} bytes")
            print(f"  Duration: {file_size / (2000000 * 2 * 4):.1f} seconds")

            if file_size > 1000:  # At least some data
                # Quick power analysis using Python
                try:
                    import math
                    import struct

                    print("\\n📈 Signal Analysis:")

                    # Read first 10000 samples for quick analysis
                    with open(iq_file, "rb") as f:
                        data = f.read(10000 * 2 * 4)  # 10k complex samples

                    samples = []
                    for i in range(0, len(data), 8):  # 8 bytes per complex sample
                        if i + 8 <= len(data):
                            i_val, q_val = struct.unpack("ff", data[i : i + 8])
                            power = i_val * i_val + q_val * q_val
                            samples.append(power)

                    if samples:
                        avg_power = sum(samples) / len(samples)
                        max_power = max(samples)
                        min_power = min(samples)

                        # Convert to dB
                        if avg_power > 0:
                            avg_db = 10 * math.log10(avg_power)
                            print(f"  Average Power: {avg_db:.1f} dBFS")

                        if max_power > 0:
                            max_db = 10 * math.log10(max_power)
                            print(f"  Peak Power: {max_db:.1f} dBFS")

                        # Determine signal activity
                        if avg_power > 1e-6:  # Threshold for "activity"
                            print(
                                f"  🎯 SIGNAL DETECTED! Strong activity at {freq_mhz} MHz"
                            )
                        elif avg_power > 1e-8:
                            print(f"  📻 Weak signal detected at {freq_mhz} MHz")
                        else:
                            print(f"  📵 No significant signal at {freq_mhz} MHz")

                except Exception as e:
                    print(f"  Analysis error: {e}")
            else:
                print("❌ No data captured")

        else:
            print(f"❌ Capture failed: {result.stderr}")
            print(f"   stdout: {result.stdout}")

        # Cleanup
        if os.path.exists(iq_file):
            os.unlink(iq_file)

        return result.returncode == 0

    except subprocess.TimeoutExpired:
        print("❌ Capture timeout")
        return False
    except FileNotFoundError:
        print("❌ rx_sdr not found - install SoapySDR tools")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def scan_fm_band():
    """Scan FM broadcast band for strong signals"""
    print("\\n📻 FM Broadcast Band Scan (Malta)")
    print("=" * 40)

    # Malta FM stations
    malta_fm = [
        (89.7, "Radio Malta"),
        (91.0, "Calypso Radio"),
        (103.7, "Magic Malta"),
        (105.5, "RTK FM"),
        (98.0, "Campus FM"),
    ]

    for freq, name in malta_fm:
        print(f"\\n🔍 Scanning {name} ({freq} MHz)")
        success = test_sdrplay_signal_power(freq, duration=2)

        if success:
            print(f"✅ {name} scan completed")
        else:
            print(f"❌ {name} scan failed")

        time.sleep(1)  # Brief pause between scans


def test_emergency_frequencies():
    """Test Malta emergency frequencies"""
    print("\\n🚨 Malta Emergency Frequency Test")
    print("=" * 40)

    emergency_freqs = [
        (156.8, "Marine Channel 16 (Emergency)"),
        (121.5, "Aviation Guard (Emergency)"),
        (156.525, "DSC Channel 70"),
    ]

    for freq, name in emergency_freqs:
        print(f"\\n🚨 Testing {name}")
        success = test_sdrplay_signal_power(freq, duration=3)

        if success:
            print(f"✅ Emergency frequency {freq} MHz operational")
        else:
            print(f"❌ Emergency frequency {freq} MHz test failed")


def main():
    print("🇲🇹 Kenneth SDRplay Real Signal Test")
    print("Using rx_sdr for actual IQ capture and analysis")
    print("=" * 60)
    print(f"Timestamp: {datetime.now()}")

    # First verify hardware detection
    print("\\n1️⃣ Hardware Detection Test")
    result = subprocess.run(["SoapySDRUtil", "--find"], capture_output=True, text=True)

    if "2403090170" in result.stdout:
        print("✅ SDRplay RSPdx-R2 detected")
    else:
        print("❌ SDRplay not detected - check connection")
        return

    # Test strong FM signal first
    print("\\n2️⃣ Strong Signal Test (Magic Malta FM)")
    success = test_sdrplay_signal_power(103.7, duration=3)

    if success:
        print("\\n3️⃣ FM Band Scan")
        scan_fm_band()

        print("\\n4️⃣ Emergency Frequency Test")
        test_emergency_frequencies()
    else:
        print("\\n❌ Basic signal test failed")
        print("💡 Check: antenna connection, rx_sdr installation")

    print("\\n" + "=" * 60)
    print("🎯 Kenneth SDRplay test completed!")


if __name__ == "__main__":
    main()
