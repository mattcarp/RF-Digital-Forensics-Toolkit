#!/usr/bin/env python3
"""
EXTREME SIGNAL HUNTER - LET'S FIND SOME SHIT!
Scans the spectrum and finds the strongest, weirdest signals
"""

import subprocess
import numpy as np
import time
import sys

def scan_frequency(freq_mhz, duration=0.5):
    """Quick scan at a frequency"""
    freq_hz = int(freq_mhz * 1e6)
    samples = int(2e6 * duration)  # 2 MSPS * duration
    
    cmd = f"timeout {duration+0.5} hackrf_transfer -r - -f {freq_hz} -s 2000000 -n {samples} -l 40 -g 30 2>&1"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    # Extract power from stderr
    if "average power" in result.stderr:
        power_line = [l for l in result.stderr.split('\n') if "average power" in l]
        if power_line:
            try:
                power = float(power_line[0].split("average power")[1].split("dBfs")[0].strip())
                return power
            except:
                return -100
    return -100

def main():
    print("=" * 60)
    print("    🔥 EXTREME SIGNAL HUNTER - MALTA EDITION")
    print("=" * 60)
    print("Let's find some fucking signals!\n")
    
    # Kill any stuck processes first
    subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)
    time.sleep(0.5)
    
    # INTERESTING FREQUENCY RANGES TO HUNT
    hunt_zones = [
        # Name, Start MHz, End MHz, Step MHz, Description
        ("FM Pirates", 87, 89, 0.2, "Pirate radio often hides here"),
        ("Air Band", 118, 137, 1, "Aircraft comms"),
        ("Marine VHF", 156, 163, 0.025, "Ships and coast guard"),
        ("2m Ham", 144, 148, 0.5, "Amateur radio"),
        ("Military Air", 225, 400, 5, "Military aircraft"),
        ("ISM/LoRa", 433, 435, 0.1, "IoT devices, car keys"),
        ("70cm Ham", 430, 440, 1, "Amateur radio UHF"),
        ("PMR446", 446, 446.2, 0.0125, "Walkie talkies"),
        ("ISM 868", 868, 870, 0.1, "European IoT/LoRa"),
        ("GSM 900", 925, 960, 5, "Mobile downlink"),
        ("ADS-B", 1090, 1090, 1, "Aircraft transponders"),
        ("GPS L1", 1575.42, 1575.42, 1, "GPS satellites"),
        ("GSM 1800", 1805, 1880, 10, "Mobile comms"),
        ("WiFi 2.4", 2412, 2472, 5, "WiFi/Bluetooth"),
    ]
    
    signals_found = []
    
    for zone_name, start, end, step, description in hunt_zones:
        print(f"\n🎯 HUNTING: {zone_name} ({start}-{end} MHz)")
        print(f"   {description}")
        print("   ", end="")
        
        best_freq = None
        best_power = -100
        
        freq = start
        while freq <= end:
            power = scan_frequency(freq, 0.2)  # Quick 200ms scans
            
            if power > -50:  # Strong signal!
                print("🔥", end="", flush=True)
                if power > best_power:
                    best_power = power
                    best_freq = freq
            elif power > -70:  # Medium signal
                print("📡", end="", flush=True)
            else:
                print(".", end="", flush=True)
            
            freq += step
        
        if best_freq and best_power > -60:
            print(f"\n   💎 FOUND STRONG SIGNAL: {best_freq} MHz at {best_power:.1f} dBfs")
            signals_found.append((best_freq, best_power, zone_name))
        elif best_freq:
            print(f"\n   📻 Found signal: {best_freq} MHz at {best_power:.1f} dBfs")
            signals_found.append((best_freq, best_power, zone_name))
        else:
            print("\n   😴 Nothing interesting here")
    
    print("\n" + "=" * 60)
    print("    🏆 TOP SIGNALS FOUND")
    print("=" * 60)
    
    if signals_found:
        signals_found.sort(key=lambda x: x[1], reverse=True)  # Sort by power
        for i, (freq, power, zone) in enumerate(signals_found[:10], 1):
            print(f"{i:2}. {freq:7.2f} MHz | {power:5.1f} dBfs | {zone}")
            
        print(f"\n🎉 FUCK YEAH! Found {len(signals_found)} active signals!")
        print("\n💡 To investigate a signal:")
        print(f"   hackrf_transfer -r capture.iq -f {int(signals_found[0][0]*1e6)} -s 2000000 -n 10000000")
    else:
        print("🤔 No strong signals found. Try different times or an external antenna!")
    
    print("\n🌟 Happy hunting, you magnificent bastard!")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚡ Hunt aborted! Catch you later!")
        subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)
        sys.exit(0)