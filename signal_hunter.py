#!/usr/bin/env python3
"""
Valletta Signal Hunter - Find all the interesting RF in Malta's capital
No GUI needed - pure command-line signal intelligence
"""

import subprocess
import numpy as np
import time
from datetime import datetime

class VallettaSignalHunter:
    def __init__(self):
        self.interesting_freqs = {
            # Maritime (Valletta Grand Harbour)
            156.800e6: "Marine VHF Ch16 - Emergency/Calling",
            156.050e6: "Marine VHF Ch1 - Port Operations", 
            156.525e6: "Marine VHF Ch70 - DSC Digital",
            161.975e6: "AIS 1 - Ship positions",
            162.025e6: "AIS 2 - Ship positions",
            
            # Aviation (Malta Airport nearby)
            121.500e6: "Aviation Emergency",
            118.120e6: "Malta Tower",
            121.900e6: "Malta Ground",
            134.700e6: "Malta Approach",
            1090.0e6: "ADS-B Aircraft positions",
            
            # Local Services
            156.875e6: "Malta Police",
            169.150e6: "Malta Emergency Services",
            
            # Amateur Radio
            145.750e6: "Malta 2m Repeater",
            433.350e6: "Malta 70cm Repeater",
            
            # Digital Modes
            446.00625e6: "PMR446 Ch1 (Common)",
            433.925e6: "LoRa/ISM band",
            868.0e6: "LoRa EU band",
        }
        
    def scan_frequency(self, freq, duration=0.5):
        """Quick scan of a single frequency"""
        cmd = [
            'hackrf_sweep',
            '-f', f'{int(freq/1e6-1)}:{int(freq/1e6+1)}',
            '-w', '1000000',
            '-1'
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
            lines = result.stdout.strip().split('\n')
            
            for line in lines:
                if '2025' in line and ',' in line:  # Data line
                    parts = line.split(',')
                    if len(parts) > 7:
                        # Get power reading for center frequency
                        power = float(parts[6])
                        return power
        except:
            return -100
            
        return -100
    
    def find_active_signals(self, threshold=-50):
        """Hunt for active transmissions"""
        print("═" * 60)
        print("   🎯 VALLETTA SIGNAL HUNTER - MALTA EDITION")
        print("═" * 60)
        print(f"📍 Location: Central Valletta")
        print(f"📡 Scanning {len(self.interesting_freqs)} known frequencies...")
        print(f"🔍 Activity threshold: {threshold} dBm")
        print("═" * 60)
        print("")
        
        active = []
        
        for freq, desc in self.interesting_freqs.items():
            power = self.scan_frequency(freq)
            freq_mhz = freq / 1e6
            
            status = "🔴 Silent"
            if power > threshold:
                status = "🟢 ACTIVE!"
                active.append((freq, desc, power))
            elif power > threshold - 10:
                status = "🟡 Weak"
                
            print(f"{freq_mhz:7.3f} MHz | {power:6.1f} dBm | {status} | {desc}")
            
            # Don't hammer the HackRF
            time.sleep(0.1)
        
        print("")
        print("═" * 60)
        print(f"📊 Found {len(active)} active signals!")
        
        if active:
            print("\n🎯 STRONGEST SIGNALS:")
            active.sort(key=lambda x: x[2], reverse=True)
            for freq, desc, power in active[:5]:
                print(f"   {freq/1e6:.3f} MHz: {desc} ({power:.1f} dBm)")
        
        return active
    
    def waterfall_scan(self, start_freq=80e6, stop_freq=1000e6):
        """Wide spectrum scan"""
        print("\n🌊 WIDE SPECTRUM WATERFALL SCAN")
        print(f"Scanning {start_freq/1e6:.0f} - {stop_freq/1e6:.0f} MHz...")
        
        cmd = [
            'hackrf_sweep',
            '-f', f'{int(start_freq/1e6)}:{int(stop_freq/1e6)}',
            '-w', '1000000',
            '-n', '5'
        ]
        
        subprocess.run(cmd)

def main():
    hunter = VallettaSignalHunter()
    
    print("Choose scan mode:")
    print("1. Hunt known frequencies (Maritime, Aviation, Emergency)")
    print("2. Wide spectrum scan (80-1000 MHz)")
    print("3. Continuous monitoring")
    
    # Default to option 1 for immediate results
    print("\nStarting frequency hunt...")
    active = hunter.find_active_signals()
    
    if active:
        print("\n📻 Want to listen to one? Use:")
        freq = active[0][0]
        print(f"./fm_live.sh {int(freq)}")

if __name__ == "__main__":
    main()
