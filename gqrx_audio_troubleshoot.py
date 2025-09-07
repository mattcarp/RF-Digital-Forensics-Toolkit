#!/usr/bin/env python3
"""
GQRX Audio Troubleshooting Guide for SDRplay
"""

import subprocess
import time

def print_section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)

def main():
    print_section("🔊 GQRX AUDIO TROUBLESHOOTING")
    
    print("\n📋 CHECK THESE IN GQRX:")
    
    print("\n1️⃣  INPUT DEVICE STATUS:")
    print("   - Look at the FFT display (waterfall)")
    print("   - Do you see ANY signals? (colored bands/lines)")
    print("   - If YES → Device is receiving RF")
    print("   - If NO (all blue/black) → Device not connected properly")
    
    print("\n2️⃣  IF YOU SEE SIGNALS BUT NO AUDIO:")
    
    print("\n   A. Check SQUELCH (SQL):")
    print("      - Find the SQL slider (usually on the right)")
    print("      - Drag it ALL THE WAY LEFT (minimum/off)")
    print("      - You should hear static/noise now")
    
    print("\n   B. Check AUDIO GAIN:")
    print("      - Look for audio gain slider")
    print("      - Make sure it's not at zero")
    print("      - Set to middle or higher")
    
    print("\n   C. Check DEMODULATOR:")
    print("      - For FM radio: Select 'WFM' (Wide FM)")
    print("      - NOT 'NFM' or 'AM'")
    
    print("\n   D. Check FILTER BANDWIDTH:")
    print("      - For FM broadcast: ~200 kHz")
    print("      - Click 'Filter' and adjust if needed")
    
    print("\n3️⃣  TUNING TO A STATION:")
    print("   - Set frequency: 89.700.000 MHz (Bay Radio)")
    print("   - Alternative: 91.700.000 MHz (Magic Malta)")
    print("   - Alternative: 93.000.000 MHz (Radju Malta)")
    
    print("\n4️⃣  AUDIO OUTPUT:")
    print("   - Top menu: Tools → Audio → Output Device")
    print("   - Select 'Mac mini Speakers' or your headphones")
    
    print_section("🎚️ CORRECT SETTINGS SUMMARY")
    
    print("""
    Device: Other (or RTL-SDR if it appears)
    Frequency: 89.700.000 Hz
    Mode: WFM (Wide FM)
    Filter: ~200 kHz
    SQL: All the way left (OFF)
    Audio Gain: Middle or higher
    """)
    
    print("\n💡 QUICK TEST:")
    print("   If device is working, you should at least hear:")
    print("   - Static/noise when SQL is off")
    print("   - Stronger noise when tuned to a station frequency")
    
    # Check if audio is muted system-wide
    result = subprocess.run(['osascript', '-e', 'output volume of (get volume settings)'],
                          capture_output=True, text=True)
    volume = result.stdout.strip()
    
    print(f"\n🔊 System Volume: {volume}%")
    if int(volume) == 0:
        print("   ⚠️ SYSTEM AUDIO IS MUTED! Unmute it!")
    elif int(volume) < 30:
        print("   ⚠️ System volume is low. Try increasing it.")
    
    print_section("🚨 IF STILL NO SIGNALS IN WATERFALL")
    
    print("""
    The issue is device connection. Try:
    
    1. In GQRX Configure I/O devices:
       Device: RTL-SDR RTL2832U
       (Even though you have SDRplay - sometimes this works)
    
    2. Or try Device: Other
       Device string: driver=rtlsdr,rtl=0
    
    3. Restart GQRX after changing device
    
    4. As last resort, we may need to:
       - Build SoapySDRPlay drivers
       - Or use an RTL-SDR dongle instead
    """)

if __name__ == "__main__":
    main()
