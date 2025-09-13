#!/usr/bin/env python3
"""
GOZO MARITIME FREQUENCY SCANNER
With large maritime antenna in Xaghra, Gozo
"""

import subprocess
import time
import sys

print("🌊 GOZO MARITIME FREQUENCY SCANNER")
print("📡 Location: Xaghra, Gozo - with Maritime Antenna")
print("=" * 60)

# Kill any existing processes
subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)
time.sleep(0.5)

frequencies = [
    # Maritime VHF Band
    (156.000, "Marine Ch0"),
    (156.050, "Marine Ch1 - Ship-to-Ship"),
    (156.300, "Marine Ch6 - Intership"),
    (156.375, "Marine Ch7A - Port ops"),
    (156.400, "Marine Ch8 - Intership"),
    (156.450, "Marine Ch9 - Pilotage"),
    (156.500, "Marine Ch10 - Pollution"),
    (156.550, "Marine Ch11 - Port ops"),
    (156.600, "Marine Ch12 - Port ops"),
    (156.650, "Marine Ch13 - Bridge safety"),
    (156.700, "Marine Ch14 - Port ops"),
    (156.750, "Marine Ch15 - Environmental"),
    (156.800, "Marine Ch16 - EMERGENCY"),
    (156.850, "Marine Ch17 - SAR"),
    (157.000, "Marine Ch20 - Port ops"),
    (161.975, "AIS Ch87B - Ship tracking"),
    (162.025, "AIS Ch88B - Ship tracking"),
    
    # Mediterranean Fishing Frequencies
    (156.525, "Mediterranean Fishing"),
    (156.575, "Mediterranean Fishing"),
    (156.625, "Mediterranean Fishing"),
    
    # Malta-specific frequencies
    (156.900, "Malta Ports Authority"),
    (156.950, "Malta Maritime"),
    (157.025, "Malta Coast Guard"),
    
    # Aviation (from your roof antenna)
    (118.120, "Malta Tower"),
    (121.500, "Aviation Emergency"),
    (121.700, "Malta Ground"),
    (124.200, "Malta Approach"),
    (133.900, "Malta Control"),
    
    # Local FM (to test antenna)
    (89.700, "Radio Malta"),
    (93.700, "Radio Malta 2"),
    (103.700, "Magic Malta"),
    
    # ISM/IoT bands
    (433.920, "ISM 433MHz"),
    (868.000, "LoRa EU"),
    (915.000, "ISM 915MHz"),
    
    # Emergency services
    (153.800, "Malta Emergency"),
    (446.000, "PMR446"),
    
    # ADS-B
    (1090.000, "ADS-B Aircraft"),
]

print(f"\nScanning {len(frequencies)} frequencies...")
print("\nFreq MHz | Power dBfs | Description               | Signal")
print("-" * 70)

strong_signals = []

for freq, desc in frequencies:
    # Use amplifier and high gain for maritime antenna
    cmd = f"timeout 0.5 hackrf_transfer -r - -f {int(freq*1e6)} -s 2000000 -n 1000000 -l 40 -g 47 -a 1 2>&1"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    power = -100
    if "average power" in result.stderr:
        try:
            power_line = [l for l in result.stderr.split('\n') if "average power" in l][0]
            power = float(power_line.split("average power")[1].split("dBfs")[0].strip())
        except:
            pass
    
    # Signal strength indicator
    if power > -5:
        indicator = "🔥🔥🔥 VERY STRONG!"
        strong_signals.append((freq, desc, power))
    elif power > -20:
        indicator = "💪💪 Strong"
        strong_signals.append((freq, desc, power))
    elif power > -40:
        indicator = "📡 Good"
        strong_signals.append((freq, desc, power))
    elif power > -60:
        indicator = "📻 Weak"
    else:
        indicator = "😴 Nothing"
    
    print(f"{freq:8.3f} | {power:10.1f} | {desc:25s} | {indicator}")
    sys.stdout.flush()
    time.sleep(0.2)

print("\n" + "=" * 70)
print("🎯 SCAN COMPLETE!")

if strong_signals:
    print(f"\n💪 Found {len(strong_signals)} STRONG SIGNALS:")
    print("-" * 50)
    for freq, desc, power in sorted(strong_signals, key=lambda x: x[2], reverse=True):
        print(f"  {freq:8.3f} MHz - {desc:25s} ({power:.1f} dBfs)")
    print("\n🔊 These frequencies are active and worth monitoring!")
else:
    print("\n⚠️  No strong signals detected. Check antenna connection.")

print("\n📍 Location advantage: Gozo's elevation gives excellent range!")
print("🌊 Maritime antenna optimized for VHF marine band (156-162 MHz)")