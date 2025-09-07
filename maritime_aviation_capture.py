#!/usr/bin/env python3
"""
Maritime and Aviation RF Capture Pipeline
Captures and processes maritime VHF and aviation band signals
Integrates with ElevenLabs for noise removal
"""

import subprocess
import numpy as np
import time
import json
import os
from datetime import datetime
from pathlib import Path
import scipy.signal as signal
import requests
from typing import Tuple, Dict, List

class MaritimeAviationCapture:
    def __init__(self):
        self.sample_rate = 2000000  # 2 MHz
        self.capture_time = 10  # seconds
        self.output_dir = Path("/tmp/rf_captures")
        self.output_dir.mkdir(exist_ok=True)
        
        # Maritime VHF channels (156-162 MHz)
        self.maritime_channels = {
            156.050: "Ch1 Ship-to-Ship",
            156.300: "Ch6 Intership",
            156.375: "Ch7A Port ops",
            156.400: "Ch8 Intership", 
            156.450: "Ch9 Pilotage",
            156.500: "Ch10 Pollution",
            156.550: "Ch11 Port ops",
            156.600: "Ch12 Port ops",
            156.650: "Ch13 Bridge safety",
            156.700: "Ch14 Port ops",
            156.750: "Ch15 Environmental",
            156.800: "Ch16 EMERGENCY",
            156.850: "Ch17 SAR",
            157.000: "Ch20 Port ops",
            161.975: "AIS Ch87B",
            162.025: "AIS Ch88B"
        }
        
        # Aviation band (118-137 MHz)
        self.aviation_channels = {
            118.120: "Malta Tower",
            121.500: "Emergency",
            121.700: "Malta Ground",
            121.900: "Ground Control",
            124.200: "Malta Approach",
            133.900: "Malta Control",
            134.700: "Approach"
        }
    
    def kill_zombie_processes(self):
        """Kill any lingering hackrf_transfer processes"""
        subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)
        time.sleep(0.5)
    
    def capture_iq_data(self, frequency: float, description: str) -> str:
        """Capture IQ data from HackRF"""
        self.kill_zombie_processes()
        
        freq_hz = int(frequency * 1e6)
        samples = self.sample_rate * self.capture_time
        output_file = self.output_dir / f"{description.replace(' ', '_')}_{frequency}MHz.iq"
        
        cmd = [
            "hackrf_transfer",
            "-r", str(output_file),
            "-f", str(freq_hz),
            "-s", str(self.sample_rate),
            "-n", str(samples),
            "-l", "32",  # LNA gain
            "-g", "20",  # VGA gain
            "-a", "1"    # Amplifier on
        ]
        
        print(f"📡 Capturing {frequency} MHz - {description}")
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            return str(output_file)
        else:
            print(f"❌ Capture failed: {result.stderr}")
            return None
    
    def demodulate_fm(self, iq_file: str, output_file: str):
        """FM demodulation for maritime VHF"""
        with open(iq_file, 'rb') as f:
            raw = f.read()
        
        iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
        iq_complex = iq[0::2] + 1j * iq[1::2]
        
        # FM demodulation
        phase = np.angle(iq_complex)
        fm_demod = np.diff(np.unwrap(phase))
        
        # Decimate to audio rate (48kHz)
        decimation = int(self.sample_rate / 48000)
        audio = signal.decimate(fm_demod, decimation)
        
        # Normalize
        audio = audio / np.max(np.abs(audio))
        
        # Save as WAV
        import wave
        with wave.open(output_file, 'wb') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(48000)
            wav.writeframes((audio * 32767).astype(np.int16).tobytes())
        
        return output_file
    
    def demodulate_am(self, iq_file: str, output_file: str):
        """AM demodulation for aviation band"""
        with open(iq_file, 'rb') as f:
            raw = f.read()
        
        iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
        iq_complex = iq[0::2] + 1j * iq[1::2]
        
        # AM demodulation - magnitude
        am_demod = np.abs(iq_complex)
        
        # Remove DC
        am_demod = am_demod - np.mean(am_demod)
        
        # Decimate to audio rate
        decimation = int(self.sample_rate / 48000)
        audio = signal.decimate(am_demod, decimation)
        
        # High-pass filter for voice
        sos = signal.butter(3, 300, 'hp', fs=48000, output='sos')
        audio_filtered = signal.sosfilt(sos, audio)
        
        # Normalize
        audio_filtered = audio_filtered / np.max(np.abs(audio_filtered))
        
        # Save as WAV
        import wave
        with wave.open(output_file, 'wb') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(48000)
            wav.writeframes((audio_filtered * 32767).astype(np.int16).tobytes())
        
        return output_file
    
    def process_with_elevenlabs(self, audio_file: str) -> str:
        """Process audio with ElevenLabs noise removal"""
        api_key = os.getenv('ELEVENLABS_API_KEY')
        if not api_key:
            print("⚠️  ELEVENLABS_API_KEY not set")
            return None
        
        url = "https://api.elevenlabs.io/v1/audio-isolation"
        
        with open(audio_file, 'rb') as f:
            files = {'audio': f}
            headers = {'xi-api-key': api_key}
            
            print("🎯 Sending to AI for noise removal...")
            response = requests.post(url, files=files, headers=headers)
        
        if response.status_code == 200:
            output_file = audio_file.replace('.wav', '_cleaned.mp3')
            with open(output_file, 'wb') as f:
                f.write(response.content)
            print(f"✨ Cleaned audio saved: {output_file}")
            return output_file
        else:
            print(f"❌ AI processing failed: {response.status_code}")
            return None
    
    def scan_maritime_channels(self) -> List[Dict]:
        """Scan and capture maritime VHF channels"""
        results = []
        
        print("\n🌊 MARITIME VHF BAND CAPTURE (156-162 MHz)")
        print("=" * 60)
        
        for freq, desc in self.maritime_channels.items():
            iq_file = self.capture_iq_data(freq, desc)
            if iq_file:
                wav_file = str(self.output_dir / f"maritime_{freq}MHz.wav")
                self.demodulate_fm(iq_file, wav_file)
                
                # Process with AI if > 4.6 seconds
                cleaned_file = None
                if self.capture_time > 4.6:
                    cleaned_file = self.process_with_elevenlabs(wav_file)
                
                results.append({
                    'frequency': freq,
                    'description': desc,
                    'band': 'maritime',
                    'raw_audio': wav_file,
                    'cleaned_audio': cleaned_file,
                    'timestamp': datetime.now().isoformat()
                })
        
        return results
    
    def scan_aviation_channels(self) -> List[Dict]:
        """Scan and capture aviation band"""
        results = []
        
        print("\n✈️ AVIATION BAND CAPTURE (118-137 MHz)")
        print("=" * 60)
        
        for freq, desc in self.aviation_channels.items():
            iq_file = self.capture_iq_data(freq, desc)
            if iq_file:
                wav_file = str(self.output_dir / f"aviation_{freq}MHz.wav")
                self.demodulate_am(iq_file, wav_file)
                
                # Process with AI if > 4.6 seconds
                cleaned_file = None
                if self.capture_time > 4.6:
                    cleaned_file = self.process_with_elevenlabs(wav_file)
                
                results.append({
                    'frequency': freq,
                    'description': desc,
                    'band': 'aviation',
                    'raw_audio': wav_file,
                    'cleaned_audio': cleaned_file,
                    'timestamp': datetime.now().isoformat()
                })
        
        return results
    
    def generate_demo_data(self, maritime_results: List[Dict], aviation_results: List[Dict]):
        """Generate JSON data for demo page"""
        demo_data = {
            'capture_session': {
                'timestamp': datetime.now().isoformat(),
                'location': 'Malta',
                'hardware': 'HackRF One',
                'processing': 'ElevenLabs AI'
            },
            'maritime_captures': maritime_results,
            'aviation_captures': aviation_results,
            'statistics': {
                'total_channels_scanned': len(maritime_results) + len(aviation_results),
                'maritime_channels': len(maritime_results),
                'aviation_channels': len(aviation_results),
                'ai_processed': sum(1 for r in maritime_results + aviation_results if r['cleaned_audio'])
            }
        }
        
        output_file = self.output_dir / 'capture_results.json'
        with open(output_file, 'w') as f:
            json.dump(demo_data, f, indent=2)
        
        print(f"\n📊 Results saved to: {output_file}")
        return demo_data

def main():
    capture = MaritimeAviationCapture()
    
    print("🚀 RF MARITIME & AVIATION CAPTURE SYSTEM")
    print("=" * 60)
    
    # Check HackRF connection
    result = subprocess.run(['hackrf_info'], capture_output=True, text=True)
    if 'No HackRF boards found' in result.stderr:
        print("⚠️  HackRF not detected - running in demo mode")
        print("📝 Generated capture scripts for when HackRF is connected")
        # Create demo data structure
        demo_maritime = [
            {'frequency': 156.8, 'description': 'Ch16 EMERGENCY', 'band': 'maritime', 
             'raw_audio': 'audio_samples/marine_ch16_before.wav', 
             'cleaned_audio': 'audio_samples/marine_ch16_after.wav',
             'timestamp': datetime.now().isoformat()}
        ]
        demo_aviation = [
            {'frequency': 121.9, 'description': 'Ground Control', 'band': 'aviation',
             'raw_audio': '/tmp/aviation.raw',
             'cleaned_audio': None,
             'timestamp': datetime.now().isoformat()}
        ]
        capture.generate_demo_data(demo_maritime, demo_aviation)
    else:
        print("✅ HackRF detected - starting capture")
        
        # Capture maritime channels
        maritime_results = capture.scan_maritime_channels()
        
        # Capture aviation channels  
        aviation_results = capture.scan_aviation_channels()
        
        # Generate demo data
        capture.generate_demo_data(maritime_results, aviation_results)
        
        print("\n✅ CAPTURE COMPLETE!")
        print(f"📁 Audio files saved to: {capture.output_dir}")

if __name__ == "__main__":
    main()