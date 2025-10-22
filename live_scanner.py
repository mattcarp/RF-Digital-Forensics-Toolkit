#!/usr/bin/env python3
"""
LIVE SCANNER - Jumps between interesting frequencies
Shows what's actually transmitting RIGHT NOW
"""

import random
import subprocess
import time

# Kill any stuck processes
subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)
time.sleep(0.5)

print("=" * 60)
print("   🎯 LIVE FREQUENCY HOPPER - MALTA SIGNALS")
print("=" * 60)
print("Jumping between frequencies to find active signals...\n")

# Mix of frequencies where we might find activity
targets = [
    # FM Radio (known active)
    (89.7, "Radio Malta FM", 2e6),
    (103.7, "Magic Malta FM", 2e6),
    (106.0, "ONE Radio FM", 2e6),
    # Aviation (might catch planes)
    (121.5, "Aviation Emergency", 2e6),
    (121.9, "Malta Ground", 2e6),
    (134.7, "Malta Approach", 2e6),
    # Marine (Mediterranean shipping)
    (156.8, "Marine Ch16 Emergency", 0.5e6),
    (156.05, "Port Operations", 0.5e6),
    (161.975, "AIS Ship tracking", 0.5e6),
    # ISM/IoT (always active)
    (433.92, "ISM/Car keys/Weather", 2e6),
    (868.1, "EU LoRa/Smart meters", 2e6),
    # Amateur Radio
    (145.75, "Malta 2m Repeater", 0.5e6),
    (433.35, "Malta 70cm Repeater", 0.5e6),
    # Aircraft
    (1090.0, "ADS-B Aircraft", 2e6),
    # Satellite
    (137.1, "NOAA Weather Satellite", 0.5e6),
    (137.9125, "NOAA 18", 0.5e6),
    # WiFi/Bluetooth
    (2437.0, "WiFi Channel 6", 20e6),
    (2412.0, "WiFi Channel 1", 20e6),
]

print("Press Ctrl+C to stop\n")
print("Freq MHz | Power  | Description")
print("-" * 60)

try:
    while True:
        freq, desc, bandwidth = random.choice(targets)

        # Quick 0.5 second capture
        cmd = f"timeout 0.5 hackrf_transfer -r - -f {int(freq*1e6)} -s {int(bandwidth)} -a 1 -l 40 -g 40 2>&1"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        # Extract power
        power = -100
        if "average power" in result.stderr:
            try:
                for line in result.stderr.split("\n"):
                    if "average power" in line:
                        power = float(
                            line.split("average power")[1].split("dBfs")[0].strip()
                        )
                        break
            except:
                pass

        # Visual indicator based on signal strength
        if power > 0:
            indicator = "🔥🔥🔥"
            status = "STRONG SIGNAL!"
        elif power > -20:
            indicator = "📡📡"
            status = "Good signal"
        elif power > -40:
            indicator = "📻"
            status = "Weak signal"
        else:
            indicator = "..."
            status = "Scanning"

        # Only print if we found something
        if power > -40:
            print(f"\r{freq:7.1f} | {power:+6.1f} | {desc:25s} {indicator} {status}")
        else:
            print(
                f"\r{freq:7.1f} | ------ | {desc:25s} ... Scanning", end="", flush=True
            )

        time.sleep(0.1)  # Brief pause between hops

except KeyboardInterrupt:
    print("\n\n✅ Scan stopped!")
    subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)
