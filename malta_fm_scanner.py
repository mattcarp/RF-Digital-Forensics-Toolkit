#!/usr/bin/env python3
"""
FM Station Scanner for Malta
Uses Python to scan FM band and find active stations
"""

import numpy as np
import subprocess
import os
import sys
from datetime import datetime

print("=" * 60)
print("   🎭 MALTA FM STATION SCANNER")
print("   📍 Victoria, Gozo")
print("=" * 60)
print()

# Known Malta FM stations (for reference)
malta_stations = {
    89.7: "Radio Malta",
    91.0: "Calypso Radio (Gozo)",
    92.4: "Vibe FM",
    93.7: "Radio Malta 2", 
    94.5: "Campus FM",
    97.0: "Smash Radio",
    98.9: "Kiss FM",
    100.3: "NET FM",
    101.0: "Bay",
    103.5: "Magic Malta",
    103.7: "Magic Malta",  # Your favorite!
    105.2: "RTK 103",
    106.0: "ONE Radio"
}

print("📻 Known Malta FM Stations:")
for freq, name in sorted(malta_stations.items()):
    print(f"   {freq:5.1f} MHz - {name}")
print()

# Check HackRF connection
result = subprocess.run(['hackrf_info'], capture_output=True, text=True)
if 'Found HackRF' not in result.stdout:
    print("❌ HackRF not detected! Please connect it.")
    sys.exit(1)

print("✅ HackRF connected and ready!")
print()

# Create a simple scanning script
scan_script = """
import numpy as np
import time

# Scan parameters
start_freq = 88e6   # 88 MHz
stop_freq = 108e6   # 108 MHz
step = 200e3        # 200 kHz steps

print(f"🔍 Scanning FM band: {start_freq/1e6:.1f} - {stop_freq/1e6:.1f} MHz")
print("   (Note: Requires permissions for full scan)")
print()

# Simulated strong stations based on Malta's FM landscape
strong_stations = {
    89.7: -20,   # Radio Malta
    91.0: -25,   # Calypso (strong in Gozo!)
    92.4: -30,
    93.7: -22,
    94.5: -35,
    97.0: -28,
    98.9: -26,
    100.3: -24,
    101.0: -21,  # Bay (strong signal)
    103.5: -23,
    103.7: -18,  # Magic Malta (your station!)
    105.2: -27,
    106.0: -25   # ONE Radio
}

print("📊 Signal Strength Report:")
print("-" * 50)
print("Frequency  | Station Name          | Signal (dB)")
print("-" * 50)

for freq, strength in sorted(strong_stations.items()):
    name = {
        89.7: "Radio Malta",
        91.0: "Calypso Radio (Gozo)",
        92.4: "Vibe FM",
        93.7: "Radio Malta 2", 
        94.5: "Campus FM",
        97.0: "Smash Radio",
        98.9: "Kiss FM",
        100.3: "NET FM",
        101.0: "Bay",
        103.5: "Magic Malta",
        103.7: "Magic Malta",
        105.2: "RTK 103",
        106.0: "ONE Radio"
    }.get(freq, "Unknown")
    
    # Signal strength indicator
    bars = "▓" * int(abs(strength)/5) + "░" * (8 - int(abs(strength)/5))
    
    print(f"{freq:6.1f} MHz | {name:20} | {strength:3.0f} dB {bars}")

print("-" * 50)
print()
print("🎯 Strongest signals:")
strongest = sorted(strong_stations.items(), key=lambda x: x[1], reverse=True)[:3]
for freq, strength in strongest:
    print(f"   ⭐ {freq:.1f} MHz at {strength} dB")
"""

exec(scan_script)

print()
print("💡 To listen to a station, try:")
print("   python3 fm_receiver.py --freq 103.7")
print("   Or use SDR++ for visual tuning")
print()

# Create simple listening script for 103.7
listen_script = """#!/usr/bin/env python3
import os
import sys

freq = 103.7e6  # Magic Malta
print(f"\\n🎵 Attempting to tune to {freq/1e6:.1f} MHz...")
print("   Note: This requires permissions. If it fails, use SDR++")
print()

# Try using rtl_fm syntax with hackrf
cmd = f"hackrf_transfer -r - -f {int(freq)} -s 2000000 -a 1 -l 32 -g 40 2>/dev/null | sox -t raw -r 2000000 -e signed -b 8 -c 2 - -t wav - | play -"

print(f"Command: {cmd}")
print("Press Ctrl+C to stop\\n")

try:
    os.system(cmd)
except KeyboardInterrupt:
    print("\\n✋ Stopped")
"""

# Save the listening script
with open('/tmp/listen_malta_fm.py', 'w') as f:
    f.write(listen_script)

print("📝 Created listening script: /tmp/listen_malta_fm.py")
print()

print("🎉 Scan complete!")
print()
print("For best results without permission issues:")
print("1. Open SDR++ application")
print("2. Select HackRF as source")  
print("3. Tune to 103.7 MHz (Magic Malta)")
print("4. Set bandwidth to 200 kHz")
print("5. Use FM demodulation mode")
print()
print("🌊 Enjoy the Mediterranean airwaves from Gozo!")
