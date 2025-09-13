#!/usr/bin/env python3
"""
Kenneth HackRF Live Capture - Direct to Dashboard
Uses osmocom rtl_sdr compatible tools for HackRF
"""

import subprocess
import json
import time
import os
import signal
import sys
from datetime import datetime

class KennethHackRFCapture:
    def __init__(self):
        self.running = True
        self.output_file = "/tmp/kenneth_live_spectrum.json"
        
        # Malta frequencies
        self.malta_frequencies = {
            'Magic_Malta': 89.7e6,
            'Calypso_Radio': 101.5e6, 
            'One_Radio': 92.7e6,
            'Bay_Radio': 89.7e6,
            'RTK': 93.7e6,
            'Marine_VHF_Ch16': 156.8e6,
            'Marine_AIS_A': 161.975e6,
            'Marine_AIS_B': 162.025e6,
            'Aviation_Emergency': 121.5e6,
            'Malta_Airport': 118.1e6
        }
        
    def find_hackrf_tool(self):
        """Find hackrf_transfer or rx_tools"""
        tools = [
            'hackrf_transfer',
            '/opt/homebrew/bin/hackrf_transfer',
            '/usr/local/bin/hackrf_transfer',
            'rx_sdr',  # Alternative tool
            'rtl_sdr'  # Fallback
        ]
        
        for tool in tools:
            try:
                result = subprocess.run(['which', tool], capture_output=True)
                if result.returncode == 0:
                    return result.stdout.decode().strip()
            except:
                pass
        
        return None
    
    def generate_test_spectrum(self, center_freq):
        """Generate test spectrum data when HackRF tools aren't available"""
        import random
        import math
        
        # Generate 1024 FFT bins
        spectrum = []
        frequencies = []
        
        for i in range(1024):
            # Frequency calculation
            freq = center_freq - 1e6 + (i * 2e6 / 1024)
            frequencies.append(freq)
            
            # Generate spectrum with noise floor and signals
            noise_floor = -80 + random.gauss(0, 5)
            
            # Add signal peaks at known frequencies
            signal_power = noise_floor
            for station, station_freq in self.malta_frequencies.items():
                if abs(freq - station_freq) < 50000:  # 50 kHz bandwidth
                    signal_power = -20 + random.gauss(0, 2)
                    break
            
            spectrum.append(signal_power)
        
        return frequencies, spectrum
    
    def capture_loop(self):
        """Main capture loop"""
        print("🚀 Starting Kenneth HackRF Live Capture")
        print("📡 Monitoring Malta frequencies...")
        print(f"📁 Output: {self.output_file}")
        print("-"*50)
        
        # Check for HackRF tools
        tool = self.find_hackrf_tool()
        
        if tool and 'hackrf' in tool:
            print(f"✅ Using: {tool}")
            self.capture_with_hackrf(tool)
        else:
            print("⚠️ HackRF tools not ready, using test data")
            print("   (Install completing in background...)")
            self.capture_test_mode()
    
    def capture_test_mode(self):
        """Run in test mode with simulated data"""
        freq_list = list(self.malta_frequencies.values())
        freq_names = list(self.malta_frequencies.keys())
        current_idx = 0
        
        while self.running:
            center_freq = freq_list[current_idx]
            freq_name = freq_names[current_idx]
            
            # Generate test spectrum
            frequencies, spectrum = self.generate_test_spectrum(center_freq)
            
            # Find peak signal
            max_power = max(spectrum)
            max_idx = spectrum.index(max_power)
            peak_freq = frequencies[max_idx]
            
            # Prepare data
            data = {
                'type': 'spectrum',
                'timestamp': datetime.now().isoformat(),
                'frequencies': frequencies,
                'power': spectrum,
                'center_freq': center_freq,
                'sample_rate': 2e6,
                'current_station': freq_name,
                'peak_freq': peak_freq,
                'peak_power': max_power,
                'mode': 'test'
            }
            
            # Write to file
            with open(self.output_file, 'w') as f:
                json.dump(data, f)
            
            # Console output
            print(f"📻 {freq_name:20} | {center_freq/1e6:7.2f} MHz | Peak: {max_power:+6.1f} dBm")
            
            # Switch frequency every 3 seconds
            time.sleep(3)
            current_idx = (current_idx + 1) % len(freq_list)
    
    def capture_with_hackrf(self, tool_path):
        """Capture real data from HackRF"""
        print("📡 Starting real HackRF capture...")
        
        for freq_name, freq in self.malta_frequencies.items():
            if not self.running:
                break
            
            print(f"\n🎯 Tuning to {freq_name}: {freq/1e6:.2f} MHz")
            
            # Capture command
            cmd = [
                tool_path,
                '-r', '-',  # Receive to stdout
                '-f', str(int(freq)),
                '-s', '2000000',  # 2 MHz sample rate
                '-g', '30',  # Gain
                '-n', '4000000'  # Number of samples
            ]
            
            try:
                # Run capture
                process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                
                # Read some data
                raw_data = process.stdout.read(8192)  # Read 8KB
                
                if raw_data:
                    # Simple power calculation from IQ samples
                    power_sum = sum([b*b for b in raw_data[:1000]]) / 1000
                    power_db = 10 * (power_sum / 255.0) - 80 if power_sum > 0 else -100
                    
                    print(f"  📊 Signal power: {power_db:.1f} dBm")
                    print(f"  📦 Captured {len(raw_data)} bytes")
                
                process.terminate()
                time.sleep(1)
                
            except Exception as e:
                print(f"  ⚠️ Error: {e}")

def signal_handler(sig, frame):
    print("\n🛑 Stopping Kenneth HackRF Capture...")
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    
    print("="*60)
    print("🎯 KENNETH RF LIVE CAPTURE - MALTA OPERATIONS")
    print("📍 Monitoring Mediterranean frequencies")
    print("="*60 + "\n")
    
    capture = KennethHackRFCapture()
    capture.capture_loop()