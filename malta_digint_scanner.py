#!/usr/bin/env python3
"""
Malta Digital Intelligence Scanner
Finds and identifies digital signals from Valletta rooftop
"""

import subprocess
import time

import numpy as np


def quick_scan(freq_mhz, bandwidth_mhz=2, duration=0.5):
    """Quick power measurement at frequency"""
    freq_hz = int(freq_mhz * 1e6)
    sample_rate = int(bandwidth_mhz * 1e6)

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
        "40",
        "-g",
        "50",
        "-n",
        str(int(sample_rate * duration)),
    ]

    try:
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=duration + 1
        )
        if len(result.stdout) > 1000:
            iq = (
                np.frombuffer(result.stdout[:10000], dtype=np.int8).astype(np.float32)
                / 128.0
            )
            power = np.mean(np.abs(iq) ** 2)
            return 10 * np.log10(power + 1e-10) if power > 0 else -100
    except:
        pass
    return -100


print("=" * 60)
print("   🎯 MALTA DIGITAL INTELLIGENCE SCANNER")
print("   📍 Valletta Rooftop - Mediterranean SIGINT Hub")
print("=" * 60)

# Digital signals to hunt
targets = {
    # MARITIME
    "AIS Ships": [(161.975, "AIS Channel A"), (162.025, "AIS Channel B")],
    "Marine DSC": [(156.525, "Ch70 Digital Selective Calling")],
    # AVIATION
    "ACARS": [(131.550, "Aircraft Communications")],
    "ADS-B": [(1090.0, "Aircraft Positions")],
    # DIGITAL MODES
    "POCSAG": [(466.075, "Pager Messages")],
    "DMR": [(446.093, "Digital Mobile Radio")],
    # IoT/TELEMETRY
    "LoRa": [(868.1, "EU IoT Band"), (433.175, "ISM Band")],
    "APRS": [(144.800, "Amateur Packet Radio")],
}

print("\n🔍 Scanning for digital signals...")
print("-" * 40)

found_signals = []

for category, frequencies in targets.items():
    print(f"\n📡 {category}:")
    for freq, description in frequencies:
        power = quick_scan(freq)
        status = (
            "🟢 ACTIVE" if power > -40 else "🟡 WEAK" if power > -60 else "⚫ Silent"
        )
        print(f"   {freq:7.3f} MHz: {status} ({power:.1f} dB) - {description}")

        if power > -60:
            found_signals.append((freq, description, power, category))

        time.sleep(0.2)

print("\n" + "=" * 60)
print("   📊 DIGITAL SIGNALS DETECTED")
print("=" * 60)

if found_signals:
    print(f"\n✅ Found {len(found_signals)} active digital signals!\n")
    for freq, desc, power, cat in sorted(
        found_signals, key=lambda x: x[2], reverse=True
    ):
        print(f"   {freq:8.3f} MHz [{cat:10}] {power:5.1f} dB")
        print(f"            └─ {desc}")

    print("\n🎯 NEXT STEPS FOR SIGINT:")
    print("   1. Capture AIS ship data:")
    print("      rtl_ais -n -h 127.0.0.1")
    print("   2. Decode ACARS messages:")
    print("      acarsdec -r 0 131.550")
    print("   3. Track aircraft with ADS-B:")
    print("      dump1090 --interactive")
else:
    print("\n⚠️ No strong digital signals detected")
    print("   But we KNOW the HackRF works (we got FM radio!)")

print("\n💡 TIP: Digital signals are often short bursts")
print("   Run multiple times to catch transmissions")
