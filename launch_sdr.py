#!/usr/bin/env python3
"""
Launch SDR++ and get FM radio playing on SDRplay
Simple, direct approach - no dependencies needed
"""

import subprocess
import time
import os

def main():
    print("=" * 60)
    print("🎵 Getting FM Radio Playing on SDRplay RSPdx")
    print("=" * 60)
    
    # Check if SDRplay API is running
    result = subprocess.run(['pgrep', 'sdrplay_apiService'], 
                          capture_output=True, text=True)
    if result.stdout.strip():
        print("✅ SDRplay API Service is running")
    else:
        print("⚠️  SDRplay API Service not running")
        print("   Starting it now...")
        subprocess.run(['sudo', '/Library/SDRplayAPI/3.15.1/bin/sdrplay_apiService', '&'])
        time.sleep(2)
    
    # Launch SDR++
    print("\n📡 Launching SDR++...")
    sdrpp_path = "/Users/mattcarp/Documents/projects/RF-Digital-Forensics-Toolkit/SDR++.app"
    subprocess.Popen(['open', sdrpp_path])
    
    print("\n" + "=" * 60)
    print("📋 QUICK SETUP STEPS:")
    print("=" * 60)
    
    print("\n1️⃣  SELECT SOURCE:")
    print("   Top menu → Source dropdown → Select 'sdrplay'")
    print("   (If not visible, click refresh button)")
    
    print("\n2️⃣  START RADIO:")
    print("   Click the ▶️ PLAY button")
    
    print("\n3️⃣  TUNE TO BAY RADIO:")
    print("   Click on frequency display")
    print("   Type: 89.7")
    print("   Press Enter")
    
    print("\n4️⃣  SET MODE:")
    print("   Radio section → Mode → Select 'WFM'")
    
    print("\n5️⃣  ADJUST VOLUME:")
    print("   Use the volume slider in SDR++")
    
    print("\n" + "=" * 60)
    print("🎵 You should now hear Bay Radio Malta!")
    print("=" * 60)
    
    print("\n📻 Other Malta FM Stations to try:")
    print("   93.7 MHz - Radju Malta 2")
    print("   94.5 MHz - Kiss FM")
    print("   100.2 MHz - Net FM")
    print("   103.5 MHz - XFM")
    
    print("\n💡 Tip: Click and drag on the waterfall to tune!")

if __name__ == "__main__":
    main()
