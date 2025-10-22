#!/usr/bin/env python3
"""
POWER SCAN - Find strong signals with amplifier enabled
"""

import subprocess
import time

print("🔥 POWER SCAN WITH AMPLIFIER - LET'S FIND SIGNALS!\n")

# Kill any existing processes
subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)
time.sleep(0.5)

frequencies = [
    (88.0, "Start FM band"),
    (89.7, "Radio Malta"),
    (91.0, "Calypso Radio"),
    (93.7, "Radio Malta 2"),
    (98.9, "Kiss FM"),
    (100.3, "NET FM"),
    (101.0, "Bay"),
    (103.5, "Magic Malta"),
    (103.7, "Magic Malta"),
    (106.0, "ONE Radio"),
    (108.0, "End FM band"),
    (121.5, "Aviation Emergency"),
    (145.75, "2m Ham Repeater"),
    (156.8, "Marine Ch16"),
    (433.92, "ISM Band"),
    (446.0, "PMR446"),
    (868.0, "LoRa EU"),
    (1090.0, "ADS-B"),
    (2437.0, "WiFi Ch6"),
]

print("Freq MHz | Power dBfs | Station/Band")
print("-" * 50)

for freq, desc in frequencies:
    cmd = f"timeout 0.5 hackrf_transfer -r - -f {int(freq*1e6)} -s 2000000 -n 1000000 -l 40 -g 40 -a 1 2>&1"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

    power = -100
    if "average power" in result.stderr:
        try:
            power_line = [l for l in result.stderr.split("\n") if "average power" in l][
                0
            ]
            power = float(power_line.split("average power")[1].split("dBfs")[0].strip())
        except:
            pass

    # Signal strength indicator
    if power > 0:
        indicator = "🔥🔥🔥 FUCKING STRONG!"
    elif power > -10:
        indicator = "💪 Strong"
    elif power > -30:
        indicator = "📡 Good"
    elif power > -50:
        indicator = "📻 Weak"
    else:
        indicator = "😴 Nothing"

    print(f"{freq:7.2f} | {power:10.1f} | {desc:20s} {indicator}")
    time.sleep(0.2)  # Brief pause between frequencies

print("\n🎯 Scan complete! The strongest signals are your best targets!")
