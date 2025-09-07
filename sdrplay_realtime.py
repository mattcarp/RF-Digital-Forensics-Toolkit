#!/usr/bin/env python3
"""
SDRPlay RSPdx Real-time Integration for Kenneth
Direct integration using SoapySDR for better performance
"""

import numpy as np
import asyncio
import json
import websockets
from datetime import datetime
import threading
import queue
import time
import SoapySDR
from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32
import scipy.signal as signal

class SDRPlayRealtime:
    def __init__(self):
        self.device = None
        self.stream = None
        self.frequency = 156.8e6  # Maritime emergency
        self.sample_rate = 2e6
        self.bandwidth = 200e3
        self.gain_rf = 40
        self.gain_if = 30
        self.running = False
        
        # Data queues
        self.spectrum_queue = queue.Queue(maxsize=10)
        self.audio_queue = queue.Queue(maxsize=10)
        self.alert_queue = queue.Queue(maxsize=10)
        
        # Malta-specific monitoring frequencies
        self.malta_frequencies = {
            'maritime_emergency': {'freq': 156.8e6, 'name': 'Maritime Ch16', 'mode': 'NFM'},
            'aviation_emergency': {'freq': 121.5e6, 'name': 'Aviation Emergency', 'mode': 'AM'},
            'malta_atis': {'freq': 118.275e6, 'name': 'Malta ATIS', 'mode': 'AM'},
            'valletta_port': {'freq': 156.3e6, 'name': 'Valletta Port', 'mode': 'NFM'},
            'coast_guard': {'freq': 156.525e6, 'name': 'Malta Coast Guard', 'mode': 'NFM'},
            'ais_a': {'freq': 161.975e6, 'name': 'AIS Channel A', 'mode': 'GMSK'},
            'ais_b': {'freq': 162.025e6, 'name': 'AIS Channel B', 'mode': 'GMSK'},
            'epirb': {'freq': 406.0e6, 'name': 'EPIRB Distress', 'mode': 'BPSK'}
        }
        
        # Signal metrics
        self.signal_metrics = {
            'rssi': -100,
            'snr': 0,
            'peak_hold': -100,
            'noise_floor': -95
        }
        
    def initialize_sdr(self):
        """Initialize SDRPlay RSPdx using SoapySDR"""
        try:
            # List available devices
            results = SoapySDR.Device.enumerate()
            print("🔍 Available SDR devices:")
            for result in results:
                print(f"  - {result}")
            
            # Try to find SDRPlay device
            args = dict(driver="sdrplay")
            self.device = SoapySDR.Device(args)
            
            if not self.device:
                raise Exception("No SDRPlay device found")
            
            # Configure device
            self.device.setSampleRate(SOAPY_SDR_RX, 0, self.sample_rate)
            self.device.setFrequency(SOAPY_SDR_RX, 0, self.frequency)
            self.device.setBandwidth(SOAPY_SDR_RX, 0, self.bandwidth)
            
            # Set gains
            self.device.setGain(SOAPY_SDR_RX, 0, "RFGR", self.gain_rf)
            self.device.setGain(SOAPY_SDR_RX, 0, "IFGR", self.gain_if)
            
            # Setup stream
            self.stream = self.device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
            self.device.activateStream(self.stream)
            
            print(f"✅ SDRPlay RSPdx initialized at {self.frequency/1e6:.3f} MHz")
            print(f"📊 Sample rate: {self.sample_rate/1e6:.1f} MS/s, Bandwidth: {self.bandwidth/1e3:.0f} kHz")
            
            self.running = True
            return True
            
        except Exception as e:
            print(f"❌ SDRPlay initialization error: {e}")
            print("💡 Make sure SDRPlay API is installed and device is connected")
            return False
    
    def capture_loop(self):
        """Main capture loop for IQ data"""
        if not self.initialize_sdr():
            return
        
        buffer_size = 8192
        buff = np.zeros(buffer_size, dtype=np.complex64)
        
        print("📡 Starting RF capture...")
        
        while self.running:
            try:
                # Read IQ samples
                sr = self.device.readStream(self.stream, [buff], buffer_size)
                
                if sr.ret > 0:
                    # Process IQ data
                    iq_data = buff[:sr.ret]
                    
                    # Calculate spectrum
                    self.process_spectrum(iq_data)
                    
                    # Demodulate based on current frequency mode
                    audio = self.demodulate_signal(iq_data)
                    
                    # Detect signals and alerts
                    self.detect_signals(iq_data, audio)
                    
                    # Update metrics
                    self.update_metrics(iq_data)
                    
                    # Queue audio data
                    if audio is not None and not self.audio_queue.full():
                        self.audio_queue.put(audio)
                
            except Exception as e:
                print(f"Capture error: {e}")
                time.sleep(0.1)
        
        # Cleanup
        self.cleanup()
    
    def process_spectrum(self, iq_data):
        """Calculate and queue spectrum data"""
        try:
            # FFT for spectrum analysis
            fft_size = min(2048, len(iq_data))
            window = np.hanning(fft_size)
            windowed = iq_data[:fft_size] * window
            
            fft_data = np.fft.fft(windowed)
            fft_data = np.fft.fftshift(fft_data)
            
            # Power spectrum in dBm
            power_spectrum = 20 * np.log10(np.abs(fft_data) + 1e-10) - 30
            
            # Frequency bins
            freqs = np.fft.fftfreq(fft_size, 1/self.sample_rate)
            freqs = np.fft.fftshift(freqs) + self.frequency
            
            # Create spectrum data packet
            spectrum_data = {
                'frequencies': (freqs / 1e6).tolist(),  # MHz
                'powers': power_spectrum.tolist(),
                'center_freq': self.frequency / 1e6,
                'bandwidth': self.bandwidth / 1e6,
                'rssi': self.signal_metrics['rssi'],
                'timestamp': datetime.now().isoformat()
            }
            
            if not self.spectrum_queue.full():
                self.spectrum_queue.put(spectrum_data)
                
        except Exception as e:
            print(f"Spectrum processing error: {e}")
    
    def demodulate_signal(self, iq_data):
        """Demodulate based on signal type"""
        try:
            # Determine mode based on frequency
            mode = 'FM'  # Default
            for preset, info in self.malta_frequencies.items():
                if abs(self.frequency - info['freq']) < 1e3:
                    mode = info['mode']
                    break
            
            if mode == 'FM' or mode == 'NFM':
                return self.demodulate_fm(iq_data)
            elif mode == 'AM':
                return self.demodulate_am(iq_data)
            elif mode == 'GMSK':
                return self.demodulate_ais(iq_data)
            else:
                return None
                
        except Exception as e:
            print(f"Demodulation error: {e}")
            return None
    
    def demodulate_fm(self, iq_data):
        """FM demodulation for voice channels"""
        # Phase difference method
        phase = np.angle(iq_data)
        demod = np.diff(np.unwrap(phase))
        
        # Low-pass filter
        nyquist = self.sample_rate / 2
        cutoff = 15e3  # 15 kHz for voice
        b, a = signal.butter(5, cutoff/nyquist, btype='low')
        demod = signal.filtfilt(b, a, demod)
        
        # Decimate to audio rate
        audio_rate = 48000
        decimation = int(self.sample_rate / audio_rate)
        if decimation > 1:
            demod = signal.decimate(demod, decimation)
        
        # Normalize
        if np.max(np.abs(demod)) > 0:
            demod = demod / np.max(np.abs(demod))
        
        return demod
    
    def demodulate_am(self, iq_data):
        """AM demodulation for aviation channels"""
        # Envelope detection
        envelope = np.abs(iq_data)
        
        # Remove DC
        envelope = envelope - np.mean(envelope)
        
        # Low-pass filter
        nyquist = self.sample_rate / 2
        cutoff = 10e3  # 10 kHz for aviation voice
        b, a = signal.butter(5, cutoff/nyquist, btype='low')
        demod = signal.filtfilt(b, a, envelope)
        
        # Decimate to audio rate
        audio_rate = 48000
        decimation = int(self.sample_rate / audio_rate)
        if decimation > 1:
            demod = signal.decimate(demod, decimation)
        
        # Normalize
        if np.max(np.abs(demod)) > 0:
            demod = demod / np.max(np.abs(demod))
        
        return demod
    
    def demodulate_ais(self, iq_data):
        """GMSK demodulation for AIS signals"""
        # Simplified GMSK demodulation for AIS
        # This would need proper AIS decoder in production
        # For now, just detect presence
        power = np.mean(np.abs(iq_data)**2)
        if power > 0.01:  # Threshold for AIS detection
            return np.array([1.0])  # Signal present
        return np.array([0.0])
    
    def detect_signals(self, iq_data, audio):
        """Detect important signals and generate alerts"""
        try:
            # Calculate signal power
            power = 10 * np.log10(np.mean(np.abs(iq_data)**2) + 1e-10)
            
            # Check for distress frequencies
            if self.frequency == 156.8e6 and power > -70:  # Maritime emergency
                alert = {
                    'type': 'MARITIME_DISTRESS',
                    'frequency': self.frequency / 1e6,
                    'power': power,
                    'timestamp': datetime.now().isoformat(),
                    'priority': 'HIGH'
                }
                if not self.alert_queue.full():
                    self.alert_queue.put(alert)
                    
            elif self.frequency == 121.5e6 and power > -75:  # Aviation emergency
                alert = {
                    'type': 'AVIATION_EMERGENCY',
                    'frequency': self.frequency / 1e6,
                    'power': power,
                    'timestamp': datetime.now().isoformat(),
                    'priority': 'CRITICAL'
                }
                if not self.alert_queue.full():
                    self.alert_queue.put(alert)
                    
            elif self.frequency == 406.0e6 and power > -80:  # EPIRB
                alert = {
                    'type': 'EPIRB_DISTRESS',
                    'frequency': self.frequency / 1e6,
                    'power': power,
                    'timestamp': datetime.now().isoformat(),
                    'priority': 'CRITICAL'
                }
                if not self.alert_queue.full():
                    self.alert_queue.put(alert)
                    
        except Exception as e:
            print(f"Signal detection error: {e}")
    
    def update_metrics(self, iq_data):
        """Update signal metrics"""
        try:
            # RSSI
            power = np.mean(np.abs(iq_data)**2)
            self.signal_metrics['rssi'] = 10 * np.log10(power + 1e-10) - 30
            
            # Peak hold
            if self.signal_metrics['rssi'] > self.signal_metrics['peak_hold']:
                self.signal_metrics['peak_hold'] = self.signal_metrics['rssi']
            
            # Estimate SNR (simplified)
            signal_power = np.mean(np.abs(iq_data)**2)
            noise_power = np.var(iq_data)
            if noise_power > 0:
                self.signal_metrics['snr'] = 10 * np.log10(signal_power / noise_power)
                
        except Exception as e:
            print(f"Metrics update error: {e}")
    
    def set_frequency(self, freq_hz):
        """Change monitoring frequency"""
        self.frequency = freq_hz
        if self.device:
            self.device.setFrequency(SOAPY_SDR_RX, 0, freq_hz)
        print(f"🎚️ Tuned to {freq_hz/1e6:.3f} MHz")
    
    def set_gain(self, rf_gain=None, if_gain=None):
        """Adjust gain settings"""
        if rf_gain is not None:
            self.gain_rf = rf_gain
            if self.device:
                self.device.setGain(SOAPY_SDR_RX, 0, "RFGR", rf_gain)
        if if_gain is not None:
            self.gain_if = if_gain
            if self.device:
                self.device.setGain(SOAPY_SDR_RX, 0, "IFGR", if_gain)
        print(f"📊 Gain: RF={self.gain_rf}dB, IF={self.gain_if}dB")
    
    def cleanup(self):
        """Cleanup SDR resources"""
        if self.stream:
            self.device.deactivateStream(self.stream)
            self.device.closeStream(self.stream)
        if self.device:
            self.device = None
        print("🧹 SDR resources cleaned up")
    
    def stop(self):
        """Stop capture"""
        self.running = False


async def websocket_streamer(sdr):
    """Stream SDR data to WebSocket server"""
    ws_url = "ws://localhost:8000/ws"
    
    try:
        async with websockets.connect(ws_url) as ws:
            print(f"✅ Connected to WebSocket server")
            
            while sdr.running:
                # Stream spectrum data
                if not sdr.spectrum_queue.empty():
                    spectrum = sdr.spectrum_queue.get()
                    await ws.send(json.dumps({
                        'type': 'spectrum',
                        'data': spectrum
                    }))
                
                # Stream audio data
                if not sdr.audio_queue.empty():
                    audio = sdr.audio_queue.get()
                    await ws.send(json.dumps({
                        'type': 'audio',
                        'data': {
                            'samples': audio[:1000].tolist(),
                            'timestamp': datetime.now().isoformat()
                        }
                    }))
                
                # Stream alerts
                if not sdr.alert_queue.empty():
                    alert = sdr.alert_queue.get()
                    await ws.send(json.dumps({
                        'type': 'threat',
                        'data': {
                            'level': alert['priority'].lower(),
                            'description': f"{alert['type']} detected at {alert['frequency']} MHz",
                            'timestamp': alert['timestamp']
                        }
                    }))
                
                # Stream signal strength
                await ws.send(json.dumps({
                    'type': 'signal_strength',
                    'data': sdr.signal_metrics['rssi']
                }))
                
                await asyncio.sleep(0.1)
                
    except Exception as e:
        print(f"WebSocket error: {e}")


async def main():
    """Main entry point"""
    print("=" * 60)
    print("🌟 Kenneth SDRPlay RSPdx Real-time System")
    print("📍 Location: Malta Maritime Monitoring")
    print("=" * 60)
    
    sdr = SDRPlayRealtime()
    
    # Start capture in background thread
    capture_thread = threading.Thread(target=sdr.capture_loop)
    capture_thread.start()
    
    # Give SDR time to initialize
    await asyncio.sleep(2)
    
    # Start WebSocket streaming
    await websocket_streamer(sdr)
    
    # Cleanup
    sdr.stop()
    capture_thread.join()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✨ System stopped")
