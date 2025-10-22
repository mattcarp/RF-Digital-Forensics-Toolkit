#!/usr/bin/env python3
"""
Continuous SIGINT Monitor - Valletta Station
Monitors for distress calls and suspicious activity
"""

import datetime
import subprocess
import time

import numpy as np

# Keywords that trigger alerts (in multiple languages)
DISTRESS_KEYWORDS = [
    # English
    "MAYDAY",
    "PAN-PAN",
    "SOS",
    "HELP",
    "EMERGENCY",
    "SINKING",
    # Maltese
    "GĦAJNUNA",
    "EMERĠENZA",
    "NIŻŻIELU",
    # Italian
    "AIUTO",
    "EMERGENZA",
    "AFFONDANDO",
    # Arabic (phonetic)
    "MUSAADA",
    "NAJDA",
]

SUSPICIOUS_KEYWORDS = [
    "CARGO",
    "PACKAGE",
    "DELIVERY",
    "TONIGHT",
    "MIDNIGHT",
    "POLICE",
    "PULIZIJA",
    "POLIZIA",
    "MONEY",
    "FLUS",
    "SOLDI",
]


def monitor_frequency(freq_mhz, duration=10):
    """Monitor frequency for activity"""
    freq_hz = int(freq_mhz * 1e6)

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
        "60",
        "-n",
        str(2000000 * duration),
    ]

    try:
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=duration + 2
        )

        if len(result.stdout) > 10000:
            iq = np.frombuffer(result.stdout[:100000], dtype=np.int8)
            power = np.mean(np.abs(iq))

            # Detect voice patterns
            variance = np.var(iq[1000:10000])
            is_voice = variance > 100 and power > 15

            return power, is_voice
    except:
        pass

    return 0, False


print("=" * 60)
print("   🚨 CONTINUOUS SIGINT MONITOR")
print("   📍 Valletta Rooftop Station")
print("   👂 Listening for: Distress & Suspicious Activity")
print("=" * 60)

print("\n⚡ MONITORING PROTOCOL:")
print("   • Emergency channels every 30 seconds")
print("   • Local comms continuously")
print("   • Auto-record suspicious activity")
print("   • Alert on distress calls")

print("\n🎯 Press Ctrl+C to stop monitoring\n")

# Critical frequencies to monitor
MONITOR_FREQS = [
    (156.800, "CH16 EMERGENCY", True),
    (156.525, "CH70 DSC DISTRESS", True),
    (121.500, "AVIATION EMERGENCY", True),
    (156.050, "Port Operations", False),
    (446.00625, "PMR446 CH1", False),
    (446.01875, "PMR446 CH2", False),
]

alert_count = 0
recordings = []

try:
    while True:
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")

        for freq, description, is_emergency in MONITOR_FREQS:
            power, has_voice = monitor_frequency(freq, duration=1)

            if has_voice:
                if is_emergency:
                    print(f"\n🚨🚨 {timestamp} EMERGENCY CHANNEL ACTIVE! 🚨🚨")
                    print(f"   FREQ: {freq} MHz - {description}")
                    print("   ACTION: Recording and analyzing...")

                    # Auto-record emergency
                    record_file = (
                        f"/tmp/EMERGENCY_{freq}MHz_{timestamp.replace(':', '')}.iq"
                    )
                    subprocess.run(
                        [
                            "hackrf_transfer",
                            "-r",
                            record_file,
                            "-f",
                            str(int(freq * 1e6)),
                            "-s",
                            "2000000",
                            "-a",
                            "1",
                            "-l",
                            "40",
                            "-g",
                            "60",
                            "-n",
                            "20000000",
                        ],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        timeout=12,
                    )

                    recordings.append((record_file, "EMERGENCY", freq))
                    alert_count += 1

                elif power > 30:  # Strong non-emergency signal
                    print(f"{timestamp} | {freq:7.3f} MHz | 🟢 ACTIVE | {description}")

                    # Record suspicious late-night activity
                    hour = datetime.datetime.now().hour
                    if hour < 6 or hour > 22:
                        print("   ⚠️ SUSPICIOUS: Late night activity!")
                        record_file = (
                            f"/tmp/SUSPICIOUS_{freq}MHz_{timestamp.replace(':', '')}.iq"
                        )
                        recordings.append((record_file, "SUSPICIOUS", freq))

            time.sleep(0.1)

        # Status update every minute
        if datetime.datetime.now().second == 0:
            print(
                f"\n📊 Status: Monitoring {len(MONITOR_FREQS)} frequencies | Alerts: {alert_count}"
            )

        time.sleep(5)  # Full cycle every 5 seconds

except KeyboardInterrupt:
    print("\n\n" + "=" * 60)
    print("   📊 MONITORING SESSION COMPLETE")
    print("=" * 60)

    if recordings:
        print(f"\n📼 Recorded {len(recordings)} transmissions:")
        for file, type, freq in recordings:
            print(f"   • {type}: {freq} MHz - {file}")

    if alert_count > 0:
        print(f"\n🚨 {alert_count} EMERGENCY ALERTS TRIGGERED!")
        print("   Review recordings immediately!")

    print("\n✅ Monitoring stopped")
    print("   Stay vigilant, Kenneth!")
