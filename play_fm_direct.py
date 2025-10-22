#!/usr/bin/env python3
"""
Direct FM Radio Player for SDRplay RSPdx
Uses rtl_fm as a bridge to play FM radio directly
"""

import subprocess
import sys
import time

# Malta FM stations
MALTA_STATIONS = {
    "bay": {"freq": "89.7M", "name": "Bay Radio"},
    "radju": {"freq": "93.7M", "name": "Radju Malta 2"},
    "kiss": {"freq": "94.5M", "name": "Kiss FM"},
    "calypso": {"freq": "96.3M", "name": "Calypso Radio"},
    "vibe": {"freq": "97.7M", "name": "Vibe FM"},
    "net": {"freq": "100.2M", "name": "Net FM"},
    "mfm": {"freq": "101.9M", "name": "M FM"},
    "xfm": {"freq": "103.5M", "name": "XFM"},
    "rtk": {"freq": "105.0M", "name": "RTK Radio"},
}


def check_requirements():
    """Check if required tools are installed"""
    print("🔍 Checking requirements...")

    # Check for rtl_fm
    result = subprocess.run(["which", "rtl_fm"], capture_output=True, text=True)
    if not result.stdout.strip():
        print("❌ rtl_fm not found!")
        print("   Install with: brew install rtl-sdr")
        return False
    print("✅ rtl_fm found")

    # Check for play/sox
    result = subprocess.run(["which", "play"], capture_output=True, text=True)
    if not result.stdout.strip():
        print("❌ sox/play not found!")
        print("   Install with: brew install sox")
        return False
    print("✅ sox/play found")

    return True


def play_fm_station(station_key="bay"):
    """Play FM station using rtl_fm and sox"""
    station = MALTA_STATIONS.get(station_key, MALTA_STATIONS["bay"])

    print(f"\n📻 Tuning to {station['name']} at {station['freq']}Hz...")
    print("   Press Ctrl+C to stop\n")

    # rtl_fm command for FM demodulation
    # -M wbfm: Wide FM mode
    # -f: frequency
    # -s: sample rate (200k for good quality)
    # -r: output rate (48k for audio)
    cmd = [
        "rtl_fm",
        "-M",
        "wbfm",
        "-f",
        station["freq"],
        "-s",
        "200000",
        "-r",
        "48000",
        "-E",
        "deemp",  # De-emphasis filter
        "-F",
        "9",  # High quality resampling
        "-",  # Output to stdout
    ]

    # Play command using sox
    play_cmd = [
        "play",
        "-t",
        "raw",
        "-r",
        "48000",
        "-e",
        "signed",
        "-b",
        "16",
        "-c",
        "1",  # Mono
        "-",  # Read from stdin
    ]

    try:
        # Create pipeline: rtl_fm | play
        rtl_process = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )
        play_process = subprocess.Popen(play_cmd, stdin=rtl_process.stdout)

        print(f"🎵 Playing {station['name']}...")
        print("📊 Adjust volume with your system controls")
        print("⏹️  Press Ctrl+C to stop\n")

        # Wait for user interrupt
        play_process.wait()

    except KeyboardInterrupt:
        print("\n⏹️  Stopping playback...")
        rtl_process.terminate()
        play_process.terminate()
        time.sleep(1)
        print("✅ Stopped")
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

    return True


def main():
    print("=" * 60)
    print("🎵 Malta FM Radio Player")
    print("   Using SDRplay RSPdx")
    print("=" * 60)

    if not check_requirements():
        print("\n⚠️  Please install missing requirements first!")
        sys.exit(1)

    print("\n📻 Available stations:")
    for key, station in MALTA_STATIONS.items():
        print(f"   {key:8} - {station['freq']:7} - {station['name']}")

    print("\n" + "=" * 60)

    # Get user choice
    choice = (
        input("\nEnter station code (or press Enter for Bay Radio): ").strip().lower()
    )
    if not choice:
        choice = "bay"

    if choice not in MALTA_STATIONS:
        print(f"⚠️  Unknown station '{choice}', playing Bay Radio instead")
        choice = "bay"

    # Play the station
    play_fm_station(choice)


if __name__ == "__main__":
    main()
