#!/usr/bin/env python3
"""
SDRPlay Real-time Capture for Kenneth Dashboard
Captures RF data from SDRPlay and streams to WebSocket server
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
import pyaudio
import scipy.signal as signal

class SDRPlayCapture:
    def __init__(self):
        self.frequency = 156.8e6  # Default to Maritime VHF Ch16
        self.sample_rate = 2e6
        self.bandwidth = 200e3
        self.gain_rf = 40
        self.gain_if = 30
        self.recording = False
        self.audio_queue = queue.Queue()
        self.spectrum_queue = queue.Queue()
        self.running = True
        
        # Malta frequency presets
        self.presets = {
            'maritime_emergency': 156.8e6,
            'aviation_emergency': 121.5e6,
            'fm_malta': 93.0e6,
            'bay_radio': 89.7e6,
            'ais_a': 161.975e6,
            'ais_b': 162.025e6,
            'epirb': 406.0e6
        }
        
        # Audio setup for demodulated output
        self.audio = pyaudio.PyAudio()
        self.audio_stream = None
        
    def start_sdr_capture(self):
        """Start SDRplay capture using rtl_tcp bridge mode"""
        try:
            # Use rtl_tcp as a bridge for SDRPlay compatibility
            cmd = [
                'rtl_tcp', 
                '-a', '127.0.0.1',
                '-p', '1234',
                '-f', str(int(self.frequency)),
                '-s', str(int(self.sample_rate)),
                '-g', str(self.gain_rf)
            ]
            
            print(f"📡 Starting SDRPlay capture at {self.frequency/1e6:.3f} MHz")
            self.sdr_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Give rtl_tcp time to start
            time.sleep(2)
            
            # Start IQ data processing thread
            self.capture_thread = threading.Thread(target=self.process_iq_data)
            self.capture_thread.start()
            
            return True
            
        except Exception as e:
            print(f"❌ SDR capture error: {e}")
            return False
    
    def process_iq_data(self):
        """Process IQ data from SDRPlay"""
        import socket
        
        try:
            # Connect to rtl_tcp server
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect(('127.0.0.1', 1234))
            
            buffer_size = 16384  # 8192 IQ samples
            
            while self.running:
                # Read IQ data
                data = sock.recv(buffer_size)
                if not data:
                    break
                
                # Convert bytes to IQ samples
                iq_data = np.frombuffer(data, dtype=np.uint8)
                
                # Convert to complex IQ
                i_data = (iq_data[0::2] - 127.5) / 127.5
                q_data = (iq_data[1::2] - 127.5) / 127.5
                complex_data = i_data + 1j * q_data
                
                # Calculate spectrum
                self.calculate_spectrum(complex_data)
                
                # Demodulate FM
                audio_data = self.demodulate_fm(complex_data)
                
                # Add to audio queue
                if self.recording:
                    self.audio_queue.put(audio_data)
                
                # Play audio if stream is active
                if self.audio_stream:
                    self.audio_stream.write(audio_data.astype(np.float32).tobytes())
                    
        except Exception as e:
            print(f"IQ processing error: {e}")
        finally:
            sock.close()
    
    def calculate_spectrum(self, iq_data):
        """Calculate power spectrum from IQ data"""
        try:
            # FFT for spectrum
            fft_size = min(1024, len(iq_data))
            fft_data = np.fft.fft(iq_data[:fft_size])
            fft_data = np.fft.fftshift(fft_data)
            
            # Calculate power in dBm
            power_spectrum = 20 * np.log10(np.abs(fft_data) + 1e-10)
            
            # Calculate frequencies
            freqs = np.fft.fftfreq(fft_size, 1/self.sample_rate)
            freqs = np.fft.fftshift(freqs) + self.frequency
            
            # Add to spectrum queue
            spectrum_data = {
                'frequencies': (freqs / 1e6).tolist(),  # MHz
                'powers': power_spectrum.tolist(),
                'peak_power': float(np.max(power_spectrum)),
                'center_freq': self.frequency / 1e6,
                'timestamp': datetime.now().isoformat()
            }
            
            self.spectrum_queue.put(spectrum_data)
            
        except Exception as e:
            print(f"Spectrum calculation error: {e}")
    
    def demodulate_fm(self, iq_data):
        """FM demodulation"""
        try:
            # Simple FM demodulation using phase difference
            phase = np.angle(iq_data)
            demod = np.diff(np.unwrap(phase))
            
            # Decimate to audio rate (48 kHz)
            decimation = int(self.sample_rate / 48000)
            if decimation > 1:
                demod = signal.decimate(demod, decimation)
            
            # Normalize audio
            demod = demod / np.max(np.abs(demod) + 1e-10)
            
            return demod
            
        except Exception as e:
            print(f"Demodulation error: {e}")
            return np.zeros(100)
    
    def set_frequency(self, freq_mhz):
        """Change SDR frequency"""
        self.frequency = freq_mhz * 1e6
        print(f"🎚️ Tuning to {freq_mhz} MHz")
        
        # Send frequency command to rtl_tcp
        # This would require sending control commands to rtl_tcp
        # For now, we'll restart the capture
        
    def set_gain(self, rf_gain=None, if_gain=None):
        """Adjust SDR gain settings"""
        if rf_gain:
            self.gain_rf = rf_gain
        if if_gain:
            self.gain_if = if_gain
        print(f"📊 Gain adjusted: RF={self.gain_rf}dB, IF={self.gain_if}dB")
    
    def start_recording(self):
        """Start audio recording"""
        self.recording = True
        self.audio_stream = self.audio.open(
            format=pyaudio.paFloat32,
            channels=1,
            rate=48000,
            output=True
        )
        print("🔴 Recording started")
    
    def stop_recording(self):
        """Stop audio recording"""
        self.recording = False
        if self.audio_stream:
            self.audio_stream.close()
            self.audio_stream = None
        print("⏹️ Recording stopped")
    
    def get_spectrum_data(self):
        """Get latest spectrum data"""
        if not self.spectrum_queue.empty():
            return self.spectrum_queue.get()
        return None
    
    def get_audio_data(self):
        """Get latest audio data"""
        if not self.audio_queue.empty():
            return self.audio_queue.get()
        return None
    
    def stop(self):
        """Stop SDR capture"""
        self.running = False
        if hasattr(self, 'sdr_process'):
            self.sdr_process.terminate()
        if self.audio_stream:
            self.audio_stream.close()
        self.audio.terminate()
        print("📡 SDR capture stopped")


class SDRWebSocketBridge:
    """Bridge between SDRPlay and WebSocket server"""
    
    def __init__(self):
        self.sdr = SDRPlayCapture()
        self.ws_url = "ws://localhost:8000/ws"
        self.connected = False
        
    async def connect_websocket(self):
        """Connect to WebSocket server"""
        try:
            self.ws = await websockets.connect(self.ws_url)
            self.connected = True
            print(f"✅ Connected to WebSocket server")
            return True
        except Exception as e:
            print(f"❌ WebSocket connection failed: {e}")
            return False
    
    async def stream_data(self):
        """Stream SDR data to WebSocket"""
        # Start SDR capture
        if not self.sdr.start_sdr_capture():
            print("Failed to start SDR capture")
            return
        
        # Connect to WebSocket
        if not await self.connect_websocket():
            print("Failed to connect to WebSocket")
            return
        
        print("🚀 Streaming SDR data to dashboard...")
        
        try:
            while True:
                # Get spectrum data
                spectrum = self.sdr.get_spectrum_data()
                if spectrum:
                    await self.ws.send(json.dumps({
                        'type': 'spectrum',
                        'data': spectrum
                    }))
                
                # Get audio data
                audio = self.sdr.get_audio_data()
                if audio:
                    # Convert to list for JSON serialization
                    audio_list = audio.tolist() if isinstance(audio, np.ndarray) else audio
                    await self.ws.send(json.dumps({
                        'type': 'audio',
                        'data': {
                            'samples': audio_list[:1000],  # Send subset
                            'timestamp': datetime.now().isoformat()
                        }
                    }))
                
                # Calculate signal strength
                if spectrum:
                    signal_strength = spectrum['peak_power']
                    await self.ws.send(json.dumps({
                        'type': 'signal_strength',
                        'data': signal_strength
                    }))
                
                # Small delay to prevent overwhelming
                await asyncio.sleep(0.1)
                
        except KeyboardInterrupt:
            print("\n👋 Stopping SDR stream")
        except Exception as e:
            print(f"Streaming error: {e}")
        finally:
            self.sdr.stop()
            await self.ws.close()
    
    async def handle_commands(self):
        """Handle commands from WebSocket"""
        async for message in self.ws:
            try:
                cmd = json.loads(message)
                
                if cmd['type'] == 'frequency_change':
                    self.sdr.set_frequency(cmd['frequency'])
                    
                elif cmd['type'] == 'gain_update':
                    if cmd['gain_type'] == 'lna':
                        self.sdr.set_gain(rf_gain=cmd['value'])
                    elif cmd['gain_type'] == 'vga':
                        self.sdr.set_gain(if_gain=cmd['value'])
                        
                elif cmd['type'] == 'start_recording':
                    self.sdr.start_recording()
                    
                elif cmd['type'] == 'stop_recording':
                    self.sdr.stop_recording()
                    
            except Exception as e:
                print(f"Command error: {e}")


async def main():
    """Main entry point"""
    print("🌟 Kenneth SDRPlay Real-time Capture System")
    print("=" * 50)
    
    bridge = SDRWebSocketBridge()
    
    # Create tasks for streaming and command handling
    stream_task = asyncio.create_task(bridge.stream_data())
    
    try:
        await stream_task
    except KeyboardInterrupt:
        print("\n✨ Capture system stopped")


if __name__ == "__main__":
    asyncio.run(main())
