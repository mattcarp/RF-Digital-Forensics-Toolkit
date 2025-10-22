#!/usr/bin/env python3
"""
Live Marine VHF Scanner for Malta
Finds active maritime signals in real-time
"""

import subprocess
import sys
import time

import numpy as np

# Marine VHF channels around Malta
MARINE_CHANNELS = {
    156.050: "Ch 1 - Port Ops",
    156.100: "Ch 2 - Port Control",
    156.150: "Ch 3 - Inter-ship",
    156.200: "Ch 4 - Ship-Shore",
    156.250: "Ch 5 - Ship-Shore",
    156.300: "Ch 6 - Inter-ship Safety",
    156.350: "Ch 7 - Inter-ship",
    156.400: "Ch 8 - Inter-ship",
    156.450: "Ch 9 - Calling",
    156.500: "Ch 10 - Pollution Control",
    156.525: "Ch 70 - DSC Digital",
    156.550: "Ch 11 - Port Ops",
    156.600: "Ch 12 - Port Ops",
    156.650: "Ch 13 - Navigation Safety",
    156.700: "Ch 14 - Port Control",
    156.750: "Ch 15 - Environmental",
    156.800: "Ch 16 - EMERGENCY/Calling",
    156.850: "Ch 17 - State Control",
    161.975: "AIS 1 - Ship Positions",
    162.025: "AIS 2 - Ship Positions",
}


def measure_signal_strength(freq_hz, duration=0.5):
    """Quick signal strength measurement"""
    sample_rate = 2000000
    num_samples = int(sample_rate * duration)

    cmd = [
        "hackrf_transfer",
        "-r",
        "-",
        "-f",
        str(freq_hz),
        "-s",
        str(sample_rate),
        "-a",
        "1",
        "-l",
        "32",
        "-g",
        "40",
        "-n",
        str(num_samples),
    ]

    try:
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=duration + 2
        )

        # Get raw IQ data
        raw_data = result.stdout
        if len(raw_data) > 0:
            # Convert to complex IQ
            iq_data = np.frombuffer(raw_data, dtype=np.int8)
            if len(iq_data) > 0:
                iq_complex = iq_data[0::2] + 1j * iq_data[1::2]
                # Calculate power
                power = np.mean(np.abs(iq_complex) ** 2)
                # Convert to dB
                power_db = 10 * np.log10(power + 1e-10)
                return power_db
    except:
        pass

    return -100  # No signal


def scan_marine_band():
    """Scan all marine channels for activity"""
    print("\n" + "=" * 60)
    print("   🚢 MALTA MARINE VHF SCANNER")
    print("   📍 Scanning from Victoria, Gozo")
    print("   🎯 Looking for active maritime traffic...")
    print("=" * 60)

    active_channels = []

    for freq_mhz, description in MARINE_CHANNELS.items():
        freq_hz = int(freq_mhz * 1e6)

        # Measure signal
        sys.stdout.write(f"\r📡 Scanning {freq_mhz:.3f} MHz - {description:<25}")
        sys.stdout.flush()

        power_db = measure_signal_strength(freq_hz)

        if power_db > -50:  # Active signal threshold
            active_channels.append((freq_mhz, description, power_db))
            print(
                f"\n   🟢 ACTIVE! {freq_mhz:.3f} MHz - {description} ({power_db:.1f} dB)"
            )

    print("\n\n" + "=" * 60)
    print(f"   📊 Found {len(active_channels)} active channels!")
    print("=" * 60)

    if active_channels:
        print("\n🎯 STRONGEST SIGNALS:")
        # Sort by signal strength
        active_channels.sort(key=lambda x: x[2], reverse=True)

        for i, (freq, desc, power) in enumerate(active_channels[:5], 1):
            bar = "█" * int((power + 60) / 2)
            print(f"   {i}. {freq:.3f} MHz - {desc}")
            print(f"      Signal: {bar} {power:.1f} dB")

        print("\n💡 To monitor a channel continuously:")
        print(
            f"   hackrf_transfer -r - -f {int(active_channels[0][0]*1e6)} -s 2000000 -a 1 -l 32 -g 40"
        )

        return active_channels
    else:
        print("\n❌ No active signals found. Try adjusting gain or check antenna.")
        return []


def monitor_channel(freq_mhz, description):
    """Monitor a specific channel for activity"""
    print(f"\n📻 Monitoring {freq_mhz:.3f} MHz - {description}")
    print("   Press Ctrl+C to stop\n")

    freq_hz = int(freq_mhz * 1e6)

    while True:
        try:
            power = measure_signal_strength(freq_hz, duration=0.2)

            if power > -50:
                bar = "█" * int((power + 60))
                print(
                    f"\r🟢 ACTIVE: {bar} {power:.1f} dB - Possible transmission!",
                    end="",
                )
            else:
                print(f"\r⚫ Quiet: {power:.1f} dB" + " " * 40, end="")

            sys.stdout.flush()
            time.sleep(0.1)

        except KeyboardInterrupt:
            print("\n\n✅ Monitoring stopped")
            break


def main():
    # Check HackRF
    try:
        subprocess.run(
            ["hackrf_info"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True
        )
        print("✅ HackRF connected!")
    except:
        print("❌ HackRF not detected! Is it connected?")
        sys.exit(1)

    # Scan for active channels
    active = scan_marine_band()

    if active:
        print("\n" + "=" * 60)
        print("   OPTIONS:")
        print("   1. Monitor strongest signal")
        print("   2. Monitor Channel 16 (Emergency)")
        print("   3. Monitor AIS ship positions")
        print("   4. Exit")
        print("=" * 60)

        try:
            choice = input("\n👉 Select option (1-4): ").strip()

            if choice == "1":
                monitor_channel(active[0][0], active[0][1])
            elif choice == "2":
                monitor_channel(156.800, "Ch 16 - EMERGENCY")
            elif choice == "3":
                monitor_channel(162.025, "AIS 2 - Ship Positions")
            else:
                print("✅ Exiting")
        except KeyboardInterrupt:
            print("\n✅ Exiting")


if __name__ == "__main__":
    main()
