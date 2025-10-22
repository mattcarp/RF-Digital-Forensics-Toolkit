#!/usr/bin/env python3
"""
Ultimate Signal Finder for Malta
Scans ALL frequencies and finds the strongest signals
"""

import subprocess
import sys

import numpy as np


def scan_frequency_range(start_mhz, stop_mhz, step_mhz=1):
    """Scan a frequency range and find signals"""
    print(f"\n🔍 Scanning {start_mhz}-{stop_mhz} MHz...")

    signals = []
    current = start_mhz

    while current <= stop_mhz:
        freq_hz = int(current * 1e6)

        # Quick power measurement
        cmd = [
            "hackrf_transfer",
            "-r",
            "-",
            "-f",
            str(freq_hz),
            "-s",
            "2000000",
            "-a",
            "1",
            "-l",
            "40",
            "-g",
            "60",  # Max gain
            "-n",
            "100000",  # Quick sample
        ]

        sys.stdout.write(f"\r📡 {current:.1f} MHz...")
        sys.stdout.flush()

        try:
            result = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=1
            )
            if len(result.stdout) > 0:
                # Quick power calculation
                iq_data = np.frombuffer(result.stdout[:10000], dtype=np.int8)
                if len(iq_data) > 0:
                    power = np.mean(np.abs(iq_data) ** 2)
                    power_db = 10 * np.log10(power + 1e-10)

                    if power_db > -40:  # Strong signal
                        signals.append((current, power_db))
                        print(f"\n   🟢 FOUND: {current:.1f} MHz at {power_db:.1f} dB!")
        except:
            pass

        current += step_mhz

    return signals


def main():
    print("=" * 60)
    print("   🎯 ULTIMATE SIGNAL FINDER - MALTA")
    print("   📍 Victoria, Gozo")
    print("   🔊 Finding ALL active signals...")
    print("=" * 60)

    # Check HackRF
    try:
        subprocess.run(
            ["hackrf_info"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True
        )
        print("✅ HackRF ready!")
    except:
        print("❌ HackRF not found!")
        sys.exit(1)

    all_signals = []

    # Scan FM band
    print("\n📻 FM RADIO BAND (88-108 MHz)")
    print("-" * 40)
    fm_signals = scan_frequency_range(88, 108, 0.2)
    all_signals.extend([("FM Radio", f, p) for f, p in fm_signals])

    # Scan aviation band
    print("\n\n✈️ AVIATION BAND (118-137 MHz)")
    print("-" * 40)
    air_signals = scan_frequency_range(118, 137, 0.025)
    all_signals.extend([("Aviation", f, p) for f, p in air_signals])

    # Scan marine VHF
    print("\n\n🚢 MARINE VHF (156-162 MHz)")
    print("-" * 40)
    marine_signals = scan_frequency_range(156, 163, 0.025)
    all_signals.extend([("Marine", f, p) for f, p in marine_signals])

    # Scan amateur 2m
    print("\n\n📡 AMATEUR RADIO 2M (144-148 MHz)")
    print("-" * 40)
    ham_signals = scan_frequency_range(144, 148, 0.025)
    all_signals.extend([("Amateur", f, p) for f, p in ham_signals])

    # Print results
    print("\n\n" + "=" * 60)
    print("   📊 SCAN COMPLETE!")
    print("=" * 60)

    if all_signals:
        print(f"\n🎯 Found {len(all_signals)} active signals!\n")

        # Sort by power
        all_signals.sort(key=lambda x: x[2], reverse=True)

        print("TOP 10 STRONGEST SIGNALS:")
        print("-" * 40)
        for i, (band, freq, power) in enumerate(all_signals[:10], 1):
            bar = "█" * int((power + 60) / 2)
            print(f"{i:2}. {freq:7.3f} MHz [{band:8}] {bar} {power:.1f} dB")

        print("\n💡 TO CAPTURE ANY SIGNAL:")
        strongest = all_signals[0]
        print(
            f"   hackrf_transfer -r capture.iq -f {int(strongest[1]*1e6)} -s 2000000 -a 1 -l 40 -g 60"
        )

        print("\n📻 TO LISTEN WITH SDR++:")
        print("   1. Open SDR++ application")
        print(f"   2. Tune to {strongest[1]:.3f} MHz")
        print("   3. Select appropriate mode (FM/AM/SSB)")
    else:
        print("\n❌ No signals found - check antenna connection!")
        print("\n🔧 TROUBLESHOOTING:")
        print("   1. Is the antenna connected?")
        print("   2. Are you near a window?")
        print("   3. Try with SDR++ GUI for visual feedback")


if __name__ == "__main__":
    main()
