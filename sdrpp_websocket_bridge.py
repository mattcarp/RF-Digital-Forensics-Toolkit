#!/usr/bin/env python3
"""
SDR++ WebSocket Bridge for Kenneth Dashboard
Uses SDR++ with SDRPlay to stream RF data to modern dashboard
"""

import numpy as np
import asyncio
import json
import websockets
from datetime import datetime
import subprocess
import threading
import queue
import time
import socket
import struct
import scipy.signal as signal
import os

class SDRPlusPlusBridge:
    def __init__(self):
        self.frequency = 156.8e6  # Maritime emergency
        self.sample_rate = 2.048e6
        self.gain = 40
        self.running = False
        
        # Data queues
        self.spectrum_queue = queue.Queue(maxsize=10)
        self.audio_queue = queue.Queue(maxsize=10)
        self.alert_queue = queue.Queue(maxsize=10)
        
        # Malta critical frequencies
        self.malta_frequencies = {
            'maritime_ch16': {'freq': 156.8e6, 'name': 'Maritime Emergency', 'threshold': -70},
            'aviation_emg': {'freq': 121.5e6, 'name': 'Aviation Emergency', 'threshold': -75},
            'coast_guard': {'freq': 156.525e6, 'name': 'Malta Coast Guard', 'threshold': -75},
            'valletta_port': {'freq': 156.3e6, 'name': 'Valletta Port', 'threshold': -75},
            'ais_a': {'freq': 161.975e6, 'name': 'AIS Channel A', 'threshold': -80},
            'ais_b': {'freq': 162.025e6, 'name': 'AIS Channel B', 'threshold': -80},
            'epirb': {'freq': 406.0e6, 'name': 'EPIRB Distress', 'threshold': -85}
        }
        
        # Current monitoring
        self.current_freq_name = 'maritime_ch16'
        self.signal_strength = -100
        self.noise_floor = -95
        
        # SDR++ process
        self.sdrpp_process = None
        self.tcp_socket = None
        
    def start_sdrpp_server(self):
        """Start SDR++ in server mode"""
        try:
            # Path to SDR++ application
            sdrpp_path = "/Users/matt/Documents/projects/RF-Digital-Forensics-Toolkit/SDR++.app/Contents/MacOS/sdrpp"
            
            if not os.path.exists(sdrpp_path):
                print("❌ SDR++ not found at expected path")
                print("💡 Make sure SDR++ is installed in the project directory")
                return False
            
            print("🚀 Starting SDR++ server mode...")
            
            # Start SDR++ with server module
            # Use headless mode with TCP server
            cmd = [
                sdrpp_path,
                '--server',
                '--port', '4532',
                '--headless'
            ]
            
            self.sdrpp_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Give SDR++ time to start
            time.sleep(3)
            
            # Connect to SDR++ TCP stream
            return self.connect_to_sdrpp()
            
        except Exception as e:
            print(f"❌ SDR++ start error: {e}")
            return False
    
    def connect_to_sdrpp(self):
        """Connect to SDR++ TCP stream"""
        try:
            # Connect to SDR++ TCP server
            self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_socket.connect(('localhost', 4532))
            self.tcp_socket.settimeout(1.0)
            
            print("✅ Connected to SDR++ server")
            
            # Send initial configuration
            self.configure_sdrpp()
            
            return True
            
        except Exception as e:
            print(f"❌ Connection error: {e}")
            print("💡 Using simulated data mode instead")
            return self.start_simulated_mode()
    
    def start_simulated_mode(self):
        """Start in simulated mode for testing"""
        print("📊 Starting in simulated RF mode...")
        self.running = True
        
        # Start simulation thread
        sim_thread = threading.Thread(target=self.simulate_rf_data)
        sim_thread.daemon = True
        sim_thread.start()
        
        return True
    
    def simulate_rf_data(self):
        """Generate simulated RF data for testing"""
        while self.running:
            try:
                # Generate simulated IQ data
                samples = 2048
                t = np.linspace(0, samples/self.sample_rate, samples)
                
                # Simulate signal at current frequency with noise
                signal_freq = 1e3  # 1 kHz offset from center
                noise = np.random.randn(samples) + 1j * np.random.randn(samples)
                signal = 0.1 * np.exp(2j * np.pi * signal_freq * t)
                
                # Add occasional strong signals (simulating transmissions)
                if np.random.random() > 0.95:
                    signal = signal * 10  # Strong signal
                    self.create_alert_for_frequency()
                
                iq_data = signal + noise * 0.05
                
                # Process the simulated data
                self.process_iq_data(iq_data)
                
                time.sleep(0.1)
                
            except Exception as e:
                print(f"Simulation error: {e}")
                time.sleep(1)
    
    def configure_sdrpp(self):
        """Configure SDR++ settings"""
        try:
            # Send configuration commands
            config = {
                'command': 'configure',
                'frequency': self.frequency,
                'sample_rate': self.sample_rate,
                'gain': self.gain,
                'device': 'sdrplay'
            }
            
            config_json = json.dumps(config)
            self.tcp_socket.send(config_json.encode() + b'\n')
            
            print(f"📡 Configured: {self.frequency/1e6:.3f} MHz, {self.sample_rate/1e6} MS/s")
            
        except Exception as e:
            print(f"Configuration error: {e}")
    
    def process_iq_data(self, iq_data):
        """Process IQ data from SDR"""
        try:
            # Calculate spectrum
            spectrum = self.calculate_spectrum(iq_data)
            if spectrum and not self.spectrum_queue.full():
                self.spectrum_queue.put(spectrum)
            
            # Demodulate audio
            audio = self.demodulate_signal(iq_data)
            if len(audio) > 0 and not self.audio_queue.full():
                self.audio_queue.put(audio)
            
            # Detect signals and threats
            self.analyze_signal(iq_data)
            
        except Exception as e:
            print(f"Processing error: {e}")
    
    def calculate_spectrum(self, iq_data):
        """Calculate power spectrum"""
        try:
            # FFT with window (higher resolution)
            fft_size = min(8192, len(iq_data))  # 4x better frequency resolution
            window = np.hanning(fft_size)
            windowed = iq_data[:fft_size] * window
            
            # Compute FFT
            fft_data = np.fft.fft(windowed)
            fft_data = np.fft.fftshift(fft_data)
            
            # Power in dBm
            power_spectrum = 20 * np.log10(np.abs(fft_data) + 1e-10)
            
            # Frequency bins
            freqs = np.fft.fftfreq(fft_size, 1/self.sample_rate)
            freqs = np.fft.fftshift(freqs) + self.frequency
            
            # Update signal strength
            self.signal_strength = float(np.max(power_spectrum))
            
            # Downsample for web transmission (higher resolution)
            step = max(1, len(freqs) // 1024)  # 4x more resolution
            
            return {
                'frequencies': (freqs[::step] / 1e6).tolist(),
                'powers': power_spectrum[::step].tolist(),
                'center_freq': self.frequency / 1e6,
                'bandwidth': self.sample_rate / 1e6,
                'peak_power': self.signal_strength,
                'noise_floor': self.noise_floor,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Spectrum error: {e}")
            return None
    
    def demodulate_signal(self, iq_data):
        """Demodulate signal based on frequency"""
        try:
            # Determine modulation type
            if self.frequency < 140e6:  # Aviation band - AM
                return self.demodulate_am(iq_data)
            elif 156e6 < self.frequency < 163e6:  # Maritime - NFM
                return self.demodulate_fm(iq_data, narrow=True)
            elif 88e6 < self.frequency < 108e6:  # FM broadcast
                return self.demodulate_fm(iq_data, narrow=False)
            else:
                return self.demodulate_fm(iq_data, narrow=True)
                
        except Exception as e:
            print(f"Demod error: {e}")
            return np.array([])
    
    def demodulate_fm(self, iq_data, narrow=True):
        """FM demodulation"""
        # Phase difference method
        phase = np.angle(iq_data)
        demod = np.diff(np.unwrap(phase))
        
        # Filter
        cutoff = 3500 if narrow else 15000  # Hz
        nyquist = self.sample_rate / 2
        
        if cutoff < nyquist:
            b, a = signal.butter(5, cutoff/nyquist, 'low')
            demod = signal.lfilter(b, a, demod)
        
        # Decimate to 48kHz
        decim = int(self.sample_rate / 48000)
        if decim > 1:
            demod = signal.decimate(demod, decim)
        
        # Normalize
        if np.max(np.abs(demod)) > 0:
            demod = demod / np.max(np.abs(demod))
        
        return demod
    
    def demodulate_am(self, iq_data):
        """AM demodulation for aviation"""
        # Envelope detection
        envelope = np.abs(iq_data)
        
        # Remove DC
        envelope = envelope - np.mean(envelope)
        
        # Filter
        cutoff = 5000  # Hz for voice
        nyquist = self.sample_rate / 2
        
        if cutoff < nyquist:
            b, a = signal.butter(5, cutoff/nyquist, 'low')
            envelope = signal.lfilter(b, a, envelope)
        
        # Decimate
        decim = int(self.sample_rate / 48000)
        if decim > 1:
            envelope = signal.decimate(envelope, decim)
        
        # Normalize
        if np.max(np.abs(envelope)) > 0:
            envelope = envelope / np.max(np.abs(envelope))
        
        return envelope
    
    def analyze_signal(self, iq_data):
        """Analyze signal for threats and alerts"""
        try:
            # Calculate power
            power = 10 * np.log10(np.mean(np.abs(iq_data)**2) + 1e-10)
            
            # Check current frequency for alerts
            freq_info = self.malta_frequencies.get(self.current_freq_name, {})
            threshold = freq_info.get('threshold', -80)
            
            if power > threshold:
                self.create_alert_for_frequency()
                
        except Exception as e:
            print(f"Analysis error: {e}")
    
    def create_alert_for_frequency(self):
        """Create alert based on current frequency"""
        freq_info = self.malta_frequencies.get(self.current_freq_name, {})
        
        # Determine alert type and priority
        alert_mapping = {
            'maritime_ch16': ('MARITIME_DISTRESS', 'CRITICAL'),
            'aviation_emg': ('AVIATION_EMERGENCY', 'CRITICAL'),
            'coast_guard': ('COAST_GUARD_ACTIVITY', 'HIGH'),
            'valletta_port': ('PORT_CONTROL', 'MEDIUM'),
            'ais_a': ('VESSEL_DETECTED', 'LOW'),
            'ais_b': ('VESSEL_DETECTED', 'LOW'),
            'epirb': ('EPIRB_BEACON', 'CRITICAL')
        }
        
        alert_type, priority = alert_mapping.get(
            self.current_freq_name, 
            ('SIGNAL_DETECTED', 'LOW')
        )
        
        alert = {
            'type': alert_type,
            'frequency': self.frequency / 1e6,
            'name': freq_info.get('name', 'Unknown'),
            'strength': self.signal_strength,
            'priority': priority,
            'timestamp': datetime.now().isoformat()
        }
        
        if not self.alert_queue.full():
            self.alert_queue.put(alert)
            print(f"⚠️  {alert_type}: {freq_info.get('name')} at {self.frequency/1e6:.3f} MHz")
    
    def scan_frequencies(self):
        """Scan through Malta frequencies"""
        freq_list = list(self.malta_frequencies.keys())
        current_idx = 0
        
        while self.running:
            # Switch frequency every 5 seconds
            freq_name = freq_list[current_idx]
            freq_info = self.malta_frequencies[freq_name]
            
            self.current_freq_name = freq_name
            self.frequency = freq_info['freq']
            
            print(f"📡 Scanning: {freq_info['name']} ({self.frequency/1e6:.3f} MHz)")
            
            # Wait and scan
            time.sleep(5)
            
            # Next frequency
            current_idx = (current_idx + 1) % len(freq_list)
    
    def tune_to(self, frequency_mhz):
        """Tune to specific frequency"""
        self.frequency = frequency_mhz * 1e6
        
        # Find matching preset
        for name, info in self.malta_frequencies.items():
            if abs(info['freq'] - self.frequency) < 1e3:
                self.current_freq_name = name
                break
        
        print(f"🎚️  Tuned to {frequency_mhz} MHz")
    
    def stop(self):
        """Stop the bridge"""
        self.running = False
        
        if self.tcp_socket:
            self.tcp_socket.close()
        
        if self.sdrpp_process:
            self.sdrpp_process.terminate()
            
        print("✨ SDR++ bridge stopped")


async def stream_to_dashboard(bridge):
    """Stream data to WebSocket dashboard"""
    ws_url = "ws://localhost:8000/ws"
    
    try:
        async with websockets.connect(ws_url) as ws:
            print("✅ Connected to dashboard WebSocket")
            
            while bridge.running:
                # Send spectrum data
                if not bridge.spectrum_queue.empty():
                    spectrum = bridge.spectrum_queue.get()
                    await ws.send(json.dumps({
                        'type': 'spectrum',
                        'data': spectrum
                    }))
                
                # Send audio data
                if not bridge.audio_queue.empty():
                    audio = bridge.audio_queue.get()
                    await ws.send(json.dumps({
                        'type': 'audio',
                        'data': {
                            'samples': audio[:500].tolist(),
                            'timestamp': datetime.now().isoformat()
                        }
                    }))
                
                # Send alerts
                if not bridge.alert_queue.empty():
                    alert = bridge.alert_queue.get()
                    await ws.send(json.dumps({
                        'type': 'threat',
                        'data': {
                            'level': alert['priority'].lower(),
                            'description': f"{alert['name']}: {alert['type']}",
                            'frequency': alert['frequency'],
                            'timestamp': alert['timestamp']
                        }
                    }))
                
                # Send signal strength
                await ws.send(json.dumps({
                    'type': 'signal_strength',
                    'data': bridge.signal_strength
                }))
                
                await asyncio.sleep(0.1)
                
    except Exception as e:
        print(f"WebSocket error: {e}")


async def main():
    """Main entry point"""
    print("=" * 70)
    print("🌟 Kenneth RF Dashboard - SDR++ Bridge")
    print("📍 Malta Maritime & Aviation Monitoring System")
    print("=" * 70)
    
    # Create bridge
    bridge = SDRPlusPlusBridge()
    
    # Start SDR++ or simulated mode
    if not bridge.start_sdrpp_server():
        print("⚠️  Running in simulated mode")
    
    # Start frequency scanning in background
    scan_thread = threading.Thread(target=bridge.scan_frequencies)
    scan_thread.daemon = True
    scan_thread.start()
    
    print("\n📊 Monitoring Malta critical frequencies...")
    print("🎯 Dashboard: http://localhost:8080")
    
    # Stream to dashboard
    try:
        await stream_to_dashboard(bridge)
    except KeyboardInterrupt:
        print("\n👋 Stopping...")
    finally:
        bridge.stop()


if __name__ == "__main__":
    asyncio.run(main())
