#!/usr/bin/env python3
"""
SDRPlay RTL-SDR Bridge for Kenneth Dashboard
Uses RTL-SDR compatibility or subprocess for SDRPlay integration
"""

import numpy as np
import asyncio
import json
import websockets
from datetime import datetime
import threading
import queue
import time
import subprocess
import scipy.signal as signal
from scipy.signal import butter, lfilter, decimate

class SDRPlayRTLBridge:
    def __init__(self):
        self.frequency = 156.8e6  # Maritime emergency channel
        self.sample_rate = 2.048e6
        self.gain = 40
        self.running = False
        
        # Data queues
        self.spectrum_queue = queue.Queue(maxsize=10)
        self.audio_queue = queue.Queue(maxsize=10)
        self.alert_queue = queue.Queue(maxsize=10)
        
        # Malta monitoring frequencies
        self.malta_frequencies = {
            'maritime_ch16': 156.8e6,    # Maritime Emergency
            'aviation_emg': 121.5e6,     # Aviation Emergency  
            'valletta_port': 156.3e6,    # Valletta Port Control
            'coast_guard': 156.525e6,    # Malta Coast Guard
            'fm_malta': 93.0e6,          # Radju Malta FM
            'ais_a': 161.975e6,          # AIS Channel A
            'ais_b': 162.025e6           # AIS Channel B
        }
        
        # Signal metrics
        self.signal_strength = -100
        self.noise_floor = -95
        self.peak_freq = 0
        
        # SDR process
        self.sdr_process = None
        
    def start_rtl_capture(self):
        """Start RTL-SDR compatible capture using rtl_sdr command"""
        try:
            # Kill any existing rtl_tcp processes
            subprocess.run(['pkill', '-f', 'rtl_'], capture_output=True)
            time.sleep(1)
            
            # Start rtl_sdr to capture IQ data
            cmd = [
                'rtl_sdr',
                '-f', str(int(self.frequency)),
                '-s', str(int(self.sample_rate)),
                '-g', str(self.gain),
                '-n', str(int(self.sample_rate * 2)),  # Number of samples
                '-'  # Output to stdout
            ]
            
            print(f"📡 Starting SDR capture at {self.frequency/1e6:.3f} MHz")
            print(f"   Sample rate: {self.sample_rate/1e6} MS/s, Gain: {self.gain} dB")
            
            self.running = True
            
            # Start continuous capture loop
            capture_thread = threading.Thread(target=self.capture_loop, args=(cmd,))
            capture_thread.daemon = True
            capture_thread.start()
            
            return True
            
        except Exception as e:
            print(f"❌ RTL capture error: {e}")
            print("💡 Try: brew install rtl-sdr")
            return False
    
    def capture_loop(self, cmd):
        """Continuous capture loop"""
        while self.running:
            try:
                # Run rtl_sdr command
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL
                )
                
                # Read IQ data in chunks
                chunk_size = int(self.sample_rate * 0.1) * 2  # 0.1 second chunks
                
                while self.running:
                    # Read raw IQ bytes
                    iq_bytes = process.stdout.read(chunk_size)
                    if not iq_bytes:
                        break
                    
                    # Convert to complex IQ
                    iq_data = self.bytes_to_iq(iq_bytes)
                    
                    # Process the IQ data
                    self.process_iq_chunk(iq_data)
                
                process.terminate()
                
            except Exception as e:
                print(f"Capture loop error: {e}")
                time.sleep(1)
    
    def bytes_to_iq(self, raw_bytes):
        """Convert raw bytes to complex IQ samples"""
        # RTL-SDR outputs unsigned 8-bit IQ samples
        iq_array = np.frombuffer(raw_bytes, dtype=np.uint8)
        
        # Convert to float and normalize
        iq_float = (iq_array.astype(np.float32) - 127.5) / 127.5
        
        # Separate I and Q, create complex samples
        i_samples = iq_float[0::2]
        q_samples = iq_float[1::2]
        
        return i_samples + 1j * q_samples
    
    def process_iq_chunk(self, iq_data):
        """Process a chunk of IQ data"""
        try:
            # Calculate spectrum
            spectrum_data = self.calculate_spectrum(iq_data)
            if spectrum_data and not self.spectrum_queue.full():
                self.spectrum_queue.put(spectrum_data)
            
            # Demodulate audio
            audio = self.demodulate_fm(iq_data)
            if len(audio) > 0 and not self.audio_queue.full():
                self.audio_queue.put(audio)
            
            # Detect signals
            self.detect_signals(iq_data)
            
        except Exception as e:
            print(f"Processing error: {e}")
    
    def calculate_spectrum(self, iq_data):
        """Calculate power spectrum from IQ data"""
        try:
            # Use smaller FFT size for real-time processing
            fft_size = min(2048, len(iq_data))
            if fft_size < 256:
                return None
            
            # Apply window
            window = np.hanning(fft_size)
            windowed = iq_data[:fft_size] * window
            
            # FFT
            fft_data = np.fft.fft(windowed)
            fft_data = np.fft.fftshift(fft_data)
            
            # Power spectrum in dBm
            power_spectrum = 20 * np.log10(np.abs(fft_data) + 1e-10)
            
            # Frequency bins
            freqs = np.fft.fftfreq(fft_size, 1/self.sample_rate)
            freqs = np.fft.fftshift(freqs) + self.frequency
            
            # Find peak
            peak_idx = np.argmax(power_spectrum)
            self.peak_freq = freqs[peak_idx]
            self.signal_strength = power_spectrum[peak_idx]
            
            # Downsample for transmission (reduce data size)
            step = max(1, len(freqs) // 512)
            
            return {
                'frequencies': (freqs[::step] / 1e6).tolist(),  # MHz
                'powers': power_spectrum[::step].tolist(),
                'center_freq': self.frequency / 1e6,
                'peak_freq': self.peak_freq / 1e6,
                'signal_strength': float(self.signal_strength),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Spectrum error: {e}")
            return None
    
    def demodulate_fm(self, iq_data):
        """FM demodulation for audio"""
        try:
            if len(iq_data) < 10:
                return np.array([])
            
            # FM demodulation using instantaneous phase
            phase = np.angle(iq_data)
            phase_diff = np.diff(np.unwrap(phase))
            
            # Low-pass filter for audio
            nyquist = self.sample_rate / 2
            cutoff = 15000  # 15 kHz for voice
            order = 5
            
            b, a = butter(order, cutoff/nyquist, btype='low')
            audio = lfilter(b, a, phase_diff)
            
            # Decimate to 48 kHz audio rate
            target_rate = 48000
            decimation_factor = int(self.sample_rate / target_rate)
            
            if decimation_factor > 1:
                audio = decimate(audio, decimation_factor)
            
            # Normalize
            max_val = np.max(np.abs(audio))
            if max_val > 0:
                audio = audio / max_val
            
            return audio
            
        except Exception as e:
            print(f"Demod error: {e}")
            return np.array([])
    
    def detect_signals(self, iq_data):
        """Detect important signals and generate alerts"""
        try:
            # Calculate signal power
            power = np.mean(np.abs(iq_data)**2)
            power_dbm = 10 * np.log10(power + 1e-10)
            
            # Check for strong signals on emergency frequencies
            if self.frequency == 156.8e6 and power_dbm > -70:
                self.create_alert('MARITIME_DISTRESS', 'HIGH')
                
            elif self.frequency == 121.5e6 and power_dbm > -75:
                self.create_alert('AVIATION_EMERGENCY', 'CRITICAL')
                
            elif abs(self.frequency - 161.975e6) < 1e3 and power_dbm > -80:
                self.create_alert('AIS_VESSEL_DETECTED', 'INFO')
                
        except Exception as e:
            print(f"Detection error: {e}")
    
    def create_alert(self, alert_type, priority):
        """Create and queue an alert"""
        alert = {
            'type': alert_type,
            'frequency': self.frequency / 1e6,
            'strength': self.signal_strength,
            'priority': priority,
            'timestamp': datetime.now().isoformat()
        }
        
        if not self.alert_queue.full():
            self.alert_queue.put(alert)
            print(f"⚠️  {alert_type} detected at {self.frequency/1e6:.3f} MHz")
    
    def tune_to(self, frequency_mhz):
        """Change monitoring frequency"""
        self.frequency = frequency_mhz * 1e6
        print(f"🎚️  Tuning to {frequency_mhz} MHz")
        
        # Restart capture with new frequency
        if self.running:
            self.stop()
            time.sleep(0.5)
            self.start_rtl_capture()
    
    def set_gain(self, gain_db):
        """Set RTL-SDR gain"""
        self.gain = gain_db
        print(f"📊 Gain set to {gain_db} dB")
    
    def stop(self):
        """Stop capture"""
        self.running = False
        if self.sdr_process:
            self.sdr_process.terminate()
        subprocess.run(['pkill', '-f', 'rtl_'], capture_output=True)


class WebSocketStreamer:
    """Stream SDR data to dashboard via WebSocket"""
    
    def __init__(self, sdr):
        self.sdr = sdr
        self.ws_url = "ws://localhost:8000/ws"
        self.websocket = None
        
    async def connect(self):
        """Connect to WebSocket server"""
        try:
            self.websocket = await websockets.connect(self.ws_url)
            print(f"✅ Connected to WebSocket server")
            return True
        except Exception as e:
            print(f"❌ WebSocket connection failed: {e}")
            return False
    
    async def stream_data(self):
        """Main streaming loop"""
        if not await self.connect():
            return
        
        print("🚀 Streaming SDR data to dashboard...")
        
        try:
            while self.sdr.running:
                # Stream spectrum data
                if not self.sdr.spectrum_queue.empty():
                    spectrum = self.sdr.spectrum_queue.get()
                    await self.websocket.send(json.dumps({
                        'type': 'spectrum',
                        'data': spectrum
                    }))
                
                # Stream audio samples
                if not self.sdr.audio_queue.empty():
                    audio = self.sdr.audio_queue.get()
                    # Send subset of audio samples
                    audio_packet = {
                        'type': 'audio',
                        'data': {
                            'samples': audio[:1000].tolist(),
                            'sample_rate': 48000,
                            'timestamp': datetime.now().isoformat()
                        }
                    }
                    await self.websocket.send(json.dumps(audio_packet))
                
                # Stream alerts
                if not self.sdr.alert_queue.empty():
                    alert = self.sdr.alert_queue.get()
                    threat_packet = {
                        'type': 'threat',
                        'data': {
                            'level': alert['priority'].lower(),
                            'description': f"{alert['type']} on {alert['frequency']} MHz",
                            'frequency': alert['frequency'],
                            'timestamp': alert['timestamp']
                        }
                    }
                    await self.websocket.send(json.dumps(threat_packet))
                
                # Stream signal strength
                strength_packet = {
                    'type': 'signal_strength',
                    'data': self.sdr.signal_strength
                }
                await self.websocket.send(json.dumps(strength_packet))
                
                # Brief delay to prevent overwhelming
                await asyncio.sleep(0.05)
                
        except websockets.ConnectionClosed:
            print("📡 WebSocket connection closed")
        except Exception as e:
            print(f"Streaming error: {e}")
        finally:
            if self.websocket:
                await self.websocket.close()
    
    async def handle_control_messages(self):
        """Handle control messages from dashboard"""
        if not self.websocket:
            return
        
        try:
            async for message in self.websocket:
                data = json.loads(message)
                
                if data['type'] == 'frequency_change':
                    self.sdr.tune_to(data['frequency'])
                    
                elif data['type'] == 'gain_change':
                    self.sdr.set_gain(data['gain'])
                    
        except Exception as e:
            print(f"Control error: {e}")


async def main():
    """Main entry point"""
    print("=" * 60)
    print("🌟 Kenneth SDRPlay RTL-SDR Bridge")
    print("📍 Malta Maritime & Aviation Monitoring")
    print("=" * 60)
    
    # Initialize SDR
    sdr = SDRPlayRTLBridge()
    
    # Start SDR capture
    if not sdr.start_rtl_capture():
        print("Failed to start SDR capture")
        print("\n💡 Make sure rtl-sdr tools are installed:")
        print("   brew install rtl-sdr")
        return
    
    # Wait for capture to start
    await asyncio.sleep(2)
    
    # Initialize WebSocket streamer
    streamer = WebSocketStreamer(sdr)
    
    # Start streaming
    try:
        await streamer.stream_data()
    except KeyboardInterrupt:
        print("\n👋 Stopping...")
    finally:
        sdr.stop()
        print("✨ SDR bridge stopped")


if __name__ == "__main__":
    asyncio.run(main())
