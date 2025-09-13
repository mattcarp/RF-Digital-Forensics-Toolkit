#!/usr/bin/env python3
"""
Basic SDRplay connection test
Tests if your SDRplay device is properly connected and recognized
"""

import subprocess
import sys
import os

def test_sdrplay_connection():
    print("🔍 Testing SDRplay Connection...")
    print("=" * 50)
    
    # Check if API service is running
    try:
        result = subprocess.run(['pgrep', 'sdrplay_apiService'], 
                              capture_output=True, text=True)
        if result.stdout.strip():
            print("✅ SDRplay API Service is running (PID: {})".format(result.stdout.strip()))
        else:
            print("❌ SDRplay API Service is NOT running")
            print("   Try: sudo /Library/SDRplayAPI/3.15.1/bin/sdrplay_apiService &")
            return False
    except Exception as e:
        print(f"❌ Error checking API service: {e}")
        return False
    
    # Check USB connection
    try:
        result = subprocess.run(['system_profiler', 'SPUSBDataType'], 
                              capture_output=True, text=True)
        if '0x1df7' in result.stdout:  # SDRplay vendor ID
            print("✅ SDRplay device detected on USB")
        else:
            print("❌ No SDRplay device found on USB")
            print("   Make sure device is plugged in")
            return False
    except Exception as e:
        print(f"❌ Error checking USB: {e}")
        return False
    
    print("\n" + "=" * 50)
    print("✅ SDRplay is ready to use!")
    print("\nNext steps:")
    print("1. For GUI: Open CubicSDR from Applications")
    print("2. For Kenneth: Continue with your RF forensics toolkit")
    print("3. For testing: Try capturing FM radio at 89.7 MHz")
    
    return True

if __name__ == "__main__":
    success = test_sdrplay_connection()
    sys.exit(0 if success else 1)
