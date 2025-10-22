#!/usr/bin/env python3
"""
Quick FM Listener for SDRplay using direct API
Tunes to local Malta FM stations
"""

import subprocess
import sys
import time

# Malta FM Stations
MALTA_FM_STATIONS = {
    "89.7": "Bay Radio",
    "93.7": "Radio Malta 2",
    "94.5": "Kiss FM",
    "96.3": "Calypso Radio",
    "97.7": "Vibe FM",
    "100.2": "Net FM",
    "101.9": "M FM",
    "103.5": "XFM",
    "105.0": "RTK Radio",
}


def check_sdrplay_status():
    """Quick check if SDRplay is accessible"""
    print("🔍 Checking SDRplay status...")

    # Check API service
    result = subprocess.run(
        ["pgrep", "sdrplay_apiService"], capture_output=True, text=True
    )
    if result.stdout.strip():
        print("✅ SDRplay API Service is running")
    else:
        print("❌ SDRplay API Service NOT running!")
        print("   Start with: sudo /Library/SDRplayAPI/3.15.1/bin/sdrplay_apiService &")
        return False

    # Check if device is connected via USB
    result = subprocess.run(
        ["system_profiler", "SPUSBDataType"], capture_output=True, text=True
    )
    if "SDRplay" in result.stdout or "1df7" in result.stdout:
        print("✅ SDRplay device detected on USB")
        return True
    else:
        print("⚠️  SDRplay device not found on USB - check connection")
        return False


def main():
    print("=" * 60)
    print("🎵 Quick FM Listener for Malta")
    print("=" * 60)

    if not check_sdrplay_status():
        print("\n⚠️  Fix the issues above first!")
        sys.exit(1)

    print("\n📻 Available Malta FM Stations:")
    for freq, name in sorted(MALTA_FM_STATIONS.items()):
        print(f"   {freq} MHz - {name}")

    print("\n" + "=" * 60)
    print("📡 SDR++ Configuration:")
    print("1. In SDR++, select 'SDRplay' from Source dropdown")
    print("2. Click the play button ▶️")
    print("3. Set frequency to 89.7 MHz (Bay Radio)")
    print("4. Set mode to 'WFM' (Wide FM)")
    print("5. Adjust gain if needed (try LNA: 6, IF: 30)")
    print("\n🎧 You should hear Bay Radio playing!")
    print("=" * 60)

    # If SDR++ isn't running, offer to launch it
    result = subprocess.run(
        ["pgrep", "-f", "SDR\\+\\+"], capture_output=True, text=True
    )
    if not result.stdout.strip():
        print("\n🚀 SDR++ doesn't seem to be running.")
        response = input("Launch SDR++ now? (y/n): ")
        if response.lower() == "y":
            print("Launching SDR++...")
            subprocess.Popen(
                [
                    "open",
                    "/Users/mattcarp/Documents/projects/RF-Digital-Forensics-Toolkit/SDR++.app",
                ]
            )
            time.sleep(3)
            print("✅ SDR++ launched! Follow the configuration steps above.")


if __name__ == "__main__":
    main()
