#!/usr/bin/env python3
"""
Simple FM Radio Test for SDRplay
Uses SoapySDR if available, otherwise falls back to basic test
"""

import subprocess
import sys
import time
import os

def test_with_soapy():
    """Test SDRplay using SoapySDR"""
    print("🔍 Attempting to detect SDRplay with SoapySDR...")
    
    try:
        # Try to find SDRplay devices
        result = subprocess.run(['SoapySDRUtil', '--find'], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print("SoapySDR output:")
            print(result.stdout)
            
            if 'SDRplay' in result.stdout or '1df7' in result.stdout:
                print("✅ SDRplay detected via SoapySDR!")
                return True
            else:
                print("⚠️ SoapySDR found but no SDRplay device detected")
        else:
            print("❌ SoapySDR command failed")
            
    except FileNotFoundError:
        print("❌ SoapySDR not found in PATH")
    
    return False
def suggest_alternatives():
    """Suggest alternative testing methods"""
    print("\n" + "="*60)
    print("📡 Alternative Testing Methods:")
    print("\n1. GUI Applications:")
    print("   - CubicSDR: /Applications/CubicSDR.app")
    print("   - SDRuno: Download from sdrplay.com/downloads")
    print("   - GQRX: brew install --cask gqrx")
    
    print("\n2. Command Line (if you install rtl-sdr compatibility):")
    print("   - brew install rtl-sdr")
    print("   - rtl_test -t  (hardware test)")
    
    print("\n3. Python SDR libraries:")
    print("   - pip install pyrtlsdr (in venv)")
    print("   - pip install SimpleSoapy (in venv)")
    
    print("\n" + "="*60)
    print("🎯 Quick Test: Open CubicSDR and tune to 89.7 MHz (Bay Radio)")

def main():
    print("="*60)
    print("🔊 SDRplay FM Radio Test")
    print("="*60)
    
    # First verify API is running
    result = subprocess.run(['pgrep', 'sdrplay_apiService'], 
                          capture_output=True, text=True)
    if not result.stdout.strip():
        print("❌ SDRplay API Service not running!")
        print("Start it with: sudo /Library/SDRplayAPI/3.15.1/bin/sdrplay_apiService &")
        sys.exit(1)
    
    print("✅ API Service running")
    
    # Try SoapySDR detection
    if not test_with_soapy():
        suggest_alternatives()
    
    print("\n✨ For immediate testing, try opening CubicSDR!")
    print("   Run: open /Applications/CubicSDR.app")

if __name__ == "__main__":
    main()
