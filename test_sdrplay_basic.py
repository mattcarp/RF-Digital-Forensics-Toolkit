#!/usr/bin/env python3
"""
Basic SDRplay connection test
Tests if your SDRplay device is properly connected and recognized
"""

import glob
import os
import subprocess
import sys


def find_sdrplay_service_path():
    """Find the correct path to sdrplay_apiService"""
    # Check common paths in order of preference
    potential_paths = [
        # Library paths (newer installations)
        "/Library/SDRplayAPI/*/bin/sdrplay_apiService",
        # Legacy paths
        "/usr/local/bin/sdrplay_apiService",
    ]

    for path_pattern in potential_paths:
        if "*" in path_pattern:
            # Handle wildcard paths
            matches = glob.glob(path_pattern)
            if matches:
                return matches[0]  # Return first match
        else:
            # Direct path check
            if os.path.exists(path_pattern):
                return path_pattern

    return None


def test_sdrplay_connection():
    print("🔍 Testing SDRplay Connection...")
    print("=" * 50)

    # Check if API service is running
    try:
        result = subprocess.run(
            ["pgrep", "sdrplay_apiService"], capture_output=True, text=True
        )
        if result.stdout.strip():
            print(
                "✅ SDRplay API Service is running (PID: {})".format(
                    result.stdout.strip()
                )
            )
        else:
            print("❌ SDRplay API Service is NOT running")
            service_path = find_sdrplay_service_path()
            if service_path:
                print(f"   Try: sudo {service_path} &")
            else:
                print("   Try: sudo /Library/SDRplayAPI/*/bin/sdrplay_apiService &")
                print("        or /usr/local/bin/sdrplay_apiService &")
            return False
    except Exception as e:
        print(f"❌ Error checking API service: {e}")
        return False

    # Check USB connection
    try:
        result = subprocess.run(
            ["system_profiler", "SPUSBDataType"], capture_output=True, text=True
        )
        if "0x1df7" in result.stdout:  # SDRplay vendor ID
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
