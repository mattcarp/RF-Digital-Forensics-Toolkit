#!/usr/bin/env python3
"""
Quick SDRplay FM Receiver - Direct Control
Minimal script to receive FM radio on SDRplay
"""

import subprocess
import time
import sys

def launch_sdrpp_with_config():
    """Launch SDR++ with preset configuration for FM"""
    print("🚀 Launching SDR++ for FM reception...")
    print("=" * 60)
    
    # Path to SDR++
    sdrpp_path = "/Users/mattcarp/Documents/projects/RF-Digital-Forensics-Toolkit/SDR++.app/Contents/MacOS/sdrpp"
    
    # Launch SDR++
    print("📡 Starting SDR++...")
    subprocess.Popen([sdrpp_path])
    
    print("\n📋 Manual Configuration Steps:")
    print("1. In SDR++ window:")
    print("   - Source: Select 'SDRplay' or 'sdrplay_api'")
    print("   - Click the play button ▶️")
    print("")
    print("2. Tune to Bay Radio:")
    print("   - Enter: 89.700.000 MHz")
    print("   - Mode: WFM (Wide FM)")
    print("")
    print("3. Adjust gain if needed:")
    print("   - RF Gain: 20-40")
    print("   - IF Gain: 30-40")
    print("")
    print("🎵 You should hear Bay Radio playing!")
    print("=" * 60)

def test_soapy_after_build():
    """Test if SoapySDRPlay is working after build"""
    print("\n🔍 Testing SoapySDR with SDRplay...")
    
    # Test SoapySDRUtil
    result = subprocess.run(['SoapySDRUtil', '--find'], 
                          capture_output=True, text=True)
    
    if 'SDRplay' in result.stdout or 'sdrplay' in result.stdout.lower():
        print("✅ SDRplay detected via SoapySDR!")
        print(result.stdout)
        return True
    else:
        print("⚠️  SDRplay not detected yet")
        print("   You may need to:")
        print("   1. cd ~/soapy-sdrplay-build/SoapySDRPlay3/build")
        print("   2. sudo make install")
        print("   3. Restart SDRplay API service")
        return False

def main():
    print("=" * 60)
    print("🎵 Quick FM Receiver for SDRplay")
    print("=" * 60)
    
    # Check SDRplay API service
    result = subprocess.run(['pgrep', 'sdrplay_apiService'], 
                          capture_output=True, text=True)
    if result.stdout.strip():
        print("✅ SDRplay API Service running")
    else:
        print("⚠️  Starting SDRplay API Service...")
        subprocess.run(['sudo', '/Library/SDRplayAPI/3.15.1/bin/sdrplay_apiService', '&'])
        time.sleep(2)
    
    # Test SoapySDR
    if test_soapy_after_build():
        print("\n✨ SDRplay is ready for programmatic control!")
    else:
        print("\n📡 Falling back to SDR++ GUI...")
        launch_sdrpp_with_config()

if __name__ == "__main__":
    main()
