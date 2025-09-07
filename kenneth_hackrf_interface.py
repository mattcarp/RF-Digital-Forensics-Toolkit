#!/usr/bin/env python3
"""
Kenneth HackRF Integration - Real RF Data Pipeline
Connects HackRF One to Kenneth Live Dashboard
"""

import subprocess
import json
import asyncio
import websocket
import threading
import time
from datetime import datetime
import signal
import sys

class HackRFInterface:
    def __init__(self):
        self.process = None
        self.websocket = None
        self.running = True
        
        # Malta frequency configurations
        self.frequencies = {
            'fm_broadcast': {'center': 98e6, 'sample_rate': 2e6, 'gain': 40},
            'marine_vhf': {'center': 156.8e6, 'sample_rate': 1e6, 'gain': 30},
            'aviation': {'center': 121.5e6, 'sample_rate': 1e6, 'gain': 35},
            'ais': {'center': 162e6, 'sample_rate': 2e6, 'gain': 45}
        }
        
        self.current_freq = 'fm_broadcast'
        
    def check_hackrf(self):
        """Verify HackRF is connected"""
        try:
            result = subprocess.run(['hackrf_info'], 
                                  capture_output=True, 
                                  text=True,
                                  timeout=5)
            
            if 'Found HackRF' in result.stdout:
                print("✅ HackRF One detected!")
                # Parse serial number and version
                for line in result.stdout.split('\n'):
                    if 'Serial number' in line or 'Firmware Version' in line:
                        print(f"  {line.strip()}")
                return True
            else:
                print("❌ HackRF not found. Please check connection.")
                return False
        except FileNotFoundError:
            print("❌ hackrf_info not found. Installing hackrf tools...")
            self.install_hackrf_tools()
            return False
        except subprocess.TimeoutExpired:
            print("⚠️ HackRF check timed out")
            return False
            
    def install_hackrf_tools(self):
        """Install HackRF tools via brew"""
        print("📦 Installing HackRF tools...")
        try:
            subprocess.run(['brew', 'install', 'hackrf'], check=True)
            print("✅ HackRF tools installed")
        except:
            print("⚠️ Please install hackrf tools manually: brew install hackrf")
    
    def start_rx_capture(self):
        """Start receiving RF data from HackRF"""
        freq_config = self.frequencies[self.current_freq]
        
        cmd = [
            'hackrf_transfer',
            '-r', '-',  # Output to stdout
            '-f', str(int(freq_config['center'])),  # Center frequency
            '-s', str(int(freq_config['sample_rate'])),  # Sample rate
            '-g', str(freq_config['gain']),  # Gain
            '-n', str(int(freq_config['sample_rate'] * 2))  # Number of samples
        ]
        
        print(f"📡 Starting HackRF capture:")
        print(f"   Frequency: {freq_config['center']/1e6:.2f} MHz")
        print(f"   Sample Rate: {freq_config['sample_rate']/1e6:.1f} MHz")
        print(f"   Gain: {freq_config['gain']} dB")
        
        self.process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=65536
        )
        
        return self.process
    
    def process_iq_data(self, raw_data):
        """Convert raw IQ bytes to FFT spectrum data"""
        import struct
        import math
        
        # HackRF provides signed 8-bit IQ samples
        # Convert bytes to IQ values
        iq_samples = []
        for i in range(0, len(raw_data), 2):
            if i+1 < len(raw_data):
                i_val = struct.unpack('b', bytes([raw_data[i]]))[0] / 127.0
                q_val = struct.unpack('b', bytes([raw_data[i+1]]))[0] / 127.0
                iq_samples.append((i_val, q_val))
        
        # Simple FFT (using basic DFT for demo - replace with numpy.fft for production)
        fft_size = min(1024, len(iq_samples))
        spectrum = []
        
        for k in range(fft_size):
            real = 0
            imag = 0
            for n in range(fft_size):
                if n < len(iq_samples):
                    angle = -2 * math.pi * k * n / fft_size
                    real += iq_samples[n][0] * math.cos(angle) - iq_samples[n][1] * math.sin(angle)
                    imag += iq_samples[n][0] * math.sin(angle) + iq_samples[n][1] * math.cos(angle)
            
            # Calculate power in dB
            magnitude = math.sqrt(real*real + imag*imag)
            if magnitude > 0:
                power_db = 20 * math.log10(magnitude) - 80  # Normalize to approximately -120 to 0 dBm
            else:
                power_db = -120
            
            spectrum.append(power_db)
        
        return spectrum
    
    def run_capture_loop(self):
        """Main capture loop - reads HackRF data and sends to dashboard"""
        if not self.check_hackrf():
            return
        
        print("\n🚀 Starting Kenneth HackRF Interface...")
        
        # Start capture
        process = self.start_rx_capture()
        
        buffer_size = 65536  # 64KB chunks
        sample_count = 0
        
        try:
            while self.running:
                # Read IQ data from HackRF
                raw_data = process.stdout.read(buffer_size)
                
                if raw_data:
                    sample_count += len(raw_data) // 2
                    
                    # Process IQ data to spectrum
                    spectrum = self.process_iq_data(raw_data)
                    
                    # Create frequency array
                    freq_config = self.frequencies[self.current_freq]
                    center = freq_config['center']
                    sample_rate = freq_config['sample_rate']
                    
                    frequencies = []
                    for i in range(len(spectrum)):
                        freq = center - sample_rate/2 + (i * sample_rate / len(spectrum))
                        frequencies.append(freq)
                    
                    # Prepare data for dashboard
                    data = {
                        'type': 'spectrum',
                        'timestamp': datetime.now().isoformat(),
                        'frequencies': frequencies,
                        'power': spectrum,
                        'center_freq': center,
                        'sample_rate': sample_rate,
                        'samples_processed': sample_count
                    }
                    
                    # Send to dashboard (via WebSocket or file)
                    self.send_to_dashboard(data)
                    
                    # Print status every 100KB
                    if sample_count % 100000 < buffer_size:
                        print(f"📊 Processed {sample_count:,} samples | "
                              f"Center: {center/1e6:.2f} MHz | "
                              f"Max: {max(spectrum):.1f} dBm")
                
                time.sleep(0.1)  # 10 Hz update rate
                
        except KeyboardInterrupt:
            print("\n🛑 Stopping capture...")
        finally:
            if process:
                process.terminate()
                process.wait()
            print("✅ HackRF capture stopped")
    
    def send_to_dashboard(self, data):
        """Send data to dashboard via WebSocket or file"""
        # Option 1: Write to JSON file that dashboard can poll
        try:
            with open('/tmp/kenneth_spectrum.json', 'w') as f:
                json.dump(data, f)
        except Exception as e:
            print(f"⚠️ Error writing data: {e}")
        
        # Option 2: Send via WebSocket if connected
        if self.websocket:
            try:
                self.websocket.send(json.dumps(data))
            except:
                self.websocket = None
    
    def switch_frequency(self, freq_name):
        """Switch to different frequency band"""
        if freq_name in self.frequencies:
            self.current_freq = freq_name
            print(f"📻 Switching to {freq_name}")
            # Restart capture with new frequency
            if self.process:
                self.process.terminate()
                self.process.wait()
            self.start_rx_capture()
    
    def scan_frequencies(self):
        """Scan through configured frequencies"""
        print("🔄 Starting frequency scan...")
        freq_list = list(self.frequencies.keys())
        idx = 0
        
        while self.running:
            self.switch_frequency(freq_list[idx])
            time.sleep(5)  # Dwell time per frequency
            idx = (idx + 1) % len(freq_list)

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n🛑 Shutting down Kenneth HackRF Interface...")
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    
    print("="*60)
    print("🎯 KENNETH RF DIGITAL FORENSICS - HACKRF INTERFACE")
    print("📍 Location: Malta Mediterranean Intelligence Hub")
    print("="*60)
    
    interface = HackRFInterface()
    
    # Check for command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == '--scan':
            interface.scan_frequencies()
        elif sys.argv[1] in interface.frequencies:
            interface.current_freq = sys.argv[1]
            interface.run_capture_loop()
    else:
        # Default: FM broadcast monitoring
        interface.run_capture_loop()