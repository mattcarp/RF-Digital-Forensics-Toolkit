#!/usr/bin/env python3
"""
Live Maritime & Aviation RF Capture with ElevenLabs Voice Isolation
Captures real RF communications and processes through the pipeline
"""

import sys
import os
import numpy as np
import soundfile as sf
from pathlib import Path
import time
from datetime import datetime
import subprocess
import threading
import queue

sys.path.insert(0, 'src')
from audio_preprocessor import AudioPreprocessor
from elevenlabs_rf_processor import ElevenLabsRFProcessor

class SDRPlayCapture:
    """Interface for SDRplay RSPdx/RSPduo via SoapySDR"""
    
    def __init__(self):
        self.sample_rate = 250000  # 250 kHz bandwidth
        self.is_capturing = False
        self.capture_process = None
        
    def test_soapy_sdrplay(self):
        """Test if SoapySDR can see the SDRplay"""
        try:
            result = subprocess.run(['SoapySDRUtil', '--find'], 
                                  capture_output=True, text=True)
            if 'sdrplay' in result.stdout.lower():
                print("✅ SDRplay detected via SoapySDR")
                return True
            else:
                print("❌ SDRplay not found via SoapySDR")
                print("Available devices:")
                print(result.stdout)
                return False
        except FileNotFoundError:
            print("❌ SoapySDRUtil not found. Install SoapySDR and SDRplay module.")
            return False
            
    def capture_frequency(self, frequency_hz, duration_s=30, gain=40):
        """Capture RF from specific frequency"""
        if not self.test_soapy_sdrplay():
            return None
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        freq_mhz = frequency_hz / 1e6
        output_file = f"rf_capture_{freq_mhz:.3f}MHz_{timestamp}.wav"
        
        print(f"📡 Capturing {freq_mhz:.3f} MHz for {duration_s}s...")
        print(f"   Sample rate: {self.sample_rate/1000:.0f} kHz")
        print(f"   Gain: {gain} dB")
        print(f"   Output: {output_file}")
        
        # Use rx_sdr (part of SoapySDR tools) to capture IQ data
        cmd = [
            'rx_sdr',
            '-d', 'driver=sdrplay',
            '-s', str(self.sample_rate),
            '-f', str(frequency_hz),
            '-g', str(gain),
            '-n', str(int(self.sample_rate * duration_s)),
            f'/tmp/{output_file.replace(".wav", ".iq")}'
        ]
        
        try:
            print(f"   Command: {' '.join(cmd)}")
            self.capture_process = subprocess.run(cmd, timeout=duration_s + 10)
            
            if self.capture_process.returncode == 0:
                iq_file = f'/tmp/{output_file.replace(".wav", ".iq")}'
                wav_file = self._convert_iq_to_audio(iq_file, output_file, frequency_hz)
                return wav_file
            else:
                print(f"❌ Capture failed with return code {self.capture_process.returncode}")
                return None
                
        except subprocess.TimeoutExpired:
            print("❌ Capture timed out")
            return None
        except Exception as e:
            print(f"❌ Capture error: {e}")
            return None
            
    def _convert_iq_to_audio(self, iq_file, wav_file, center_freq):
        """Convert IQ data to demodulated audio"""
        print(f"🔄 Converting IQ to audio...")
        
        try:
            # Load IQ data (complex float32)
            iq_data = np.fromfile(iq_file, dtype=np.complex64)
            
            if len(iq_data) == 0:
                print("❌ No IQ data captured")
                return None
                
            print(f"   Loaded {len(iq_data)} IQ samples")
            
            # Simple FM demodulation for voice communications
            # Calculate instantaneous phase
            phase = np.unwrap(np.angle(iq_data))
            
            # Differentiate to get instantaneous frequency
            audio_data = np.diff(phase)
            
            # Decimate to audio sample rate
            decimation_factor = self.sample_rate // 48000  # Target 48kHz audio
            if decimation_factor > 1:
                audio_data = audio_data[::decimation_factor]
                audio_sr = 48000
            else:
                audio_sr = self.sample_rate
                
            # Normalize audio
            if len(audio_data) > 0:
                audio_data = audio_data / np.max(np.abs(audio_data)) * 0.8
                
                # Save as WAV
                sf.write(wav_file, audio_data, audio_sr)
                print(f"   ✅ Audio saved: {wav_file} ({len(audio_data)} samples @ {audio_sr}Hz)")
                
                # Clean up IQ file
                os.remove(iq_file)
                
                return Path(wav_file)
            else:
                print("❌ No audio data generated")
                return None
                
        except Exception as e:
            print(f"❌ IQ conversion failed: {e}")
            return None

class MaritimeAviationScanner:
    """Scanner for maritime and aviation frequencies with voice isolation"""
    
    def __init__(self):
        self.sdr = SDRPlayCapture()
        self.processor = None  # Will initialize if API key available
        
        # Initialize ElevenLabs processor if API key available
        try:
            self.processor = ElevenLabsRFProcessor()
            print("✅ ElevenLabs processor initialized")
        except ValueError:
            print("⚠️  No ElevenLabs API key - preprocessing only")
            self.preprocessor = AudioPreprocessor()
        
        # Key frequencies for maritime and aviation
        self.frequencies = {
            'maritime': {
                'Channel 16 (Emergency)': 156.800e6,   # VHF Marine Emergency
                'Channel 09 (Calling)': 156.450e6,     # VHF Marine Calling
                'Channel 13 (Bridge-to-Bridge)': 156.650e6,  # Ship-to-Ship
                'Channel 22A (Coast Guard)': 157.100e6, # Coast Guard Working
            },
            'aviation': {
                'Emergency (Guard)': 121.500e6,         # Aviation Emergency
                'Air Traffic Control': 118.100e6,       # Local ATC (varies by location)
                'Approach Control': 119.100e6,          # Approach/Departure
                'Ground Control': 121.900e6,            # Ground Operations
                'ATIS': 118.250e6,                      # Automated Terminal Info
            }
        }
    
    def scan_frequency(self, name, frequency, duration=30):
        """Scan a specific frequency and process through voice isolation"""
        print(f"\n🎯 Scanning: {name}")
        print(f"   Frequency: {frequency/1e6:.3f} MHz")
        print("=" * 60)
        
        # Capture RF
        rf_file = self.sdr.capture_frequency(frequency, duration)
        if not rf_file:
            return None
            
        # Process through pipeline
        results = {
            'name': name,
            'frequency': frequency,
            'rf_file': rf_file,
            'processed_file': None,
            'timestamp': datetime.now()
        }
        
        try:
            if self.processor:
                # Full pipeline: Preprocess + ElevenLabs
                print("🔧 Processing through ElevenLabs voice isolation...")
                processed_file = self.processor.process_audio(rf_file)
                results['processed_file'] = processed_file
                
                if processed_file:
                    print(f"✅ Voice isolation complete: {processed_file}")
                    
                    # Play comparison
                    print("\n🎧 Audio Comparison:")
                    print("   Playing ORIGINAL (with noise)...")
                    subprocess.run(['python3', 'play_audio.py', str(rf_file)])
                    
                    time.sleep(2)
                    
                    print("   Playing PROCESSED (voice isolated)...")
                    subprocess.run(['python3', 'play_audio.py', str(processed_file)])
                    
            else:
                # Preprocessing only
                print("🔧 Processing through audio preprocessor only...")
                processed_file = self.preprocessor.process_file(rf_file)
                results['processed_file'] = processed_file
                print(f"✅ Preprocessing complete: {processed_file}")
                
        except Exception as e:
            print(f"❌ Processing failed: {e}")
        
        return results
    
    def maritime_scan(self, duration_per_freq=20):
        """Scan maritime frequencies for voice communications"""
        print("🚢 Maritime Communications Scan")
        print("=" * 60)
        
        results = []
        for name, freq in self.frequencies['maritime'].items():
            result = self.scan_frequency(f"Maritime {name}", freq, duration_per_freq)
            if result:
                results.append(result)
                
        return results
    
    def aviation_scan(self, duration_per_freq=20):
        """Scan aviation frequencies for voice communications"""
        print("✈️  Aviation Communications Scan")
        print("=" * 60)
        
        results = []
        for name, freq in self.frequencies['aviation'].items():
            result = self.scan_frequency(f"Aviation {name}", freq, duration_per_freq)
            if result:
                results.append(result)
                
        return results
    
    def demo_scan(self):
        """Demo scan of key frequencies"""
        print("🎯 Maritime & Aviation RF Communications Demo")
        print("   With ElevenLabs Voice Isolation Pipeline")
        print("=" * 70)
        
        # Focus on most active frequencies
        demo_frequencies = [
            ("Maritime Channel 16 (Emergency)", self.frequencies['maritime']['Channel 16 (Emergency)']),
            ("Aviation Guard (Emergency)", self.frequencies['aviation']['Emergency (Guard)']),
            ("Maritime Bridge-to-Bridge", self.frequencies['maritime']['Channel 13 (Bridge-to-Bridge)']),
        ]
        
        results = []
        for name, freq in demo_frequencies:
            print(f"\n{'='*20} {name} {'='*20}")
            result = self.scan_frequency(name, freq, duration=25)
            if result:
                results.append(result)
                
            # Brief pause between frequencies
            time.sleep(3)
        
        # Summary
        print(f"\n🎉 Demo Complete!")
        print(f"📁 Captured {len(results)} frequencies")
        for result in results:
            if result['processed_file']:
                print(f"   ✅ {result['name']}: {result['rf_file']} → {result['processed_file']}")
            else:
                print(f"   ⚠️  {result['name']}: {result['rf_file']} (processing failed)")
        
        return results

def main():
    """Main demo interface"""
    scanner = MaritimeAviationScanner()
    
    print("🎙️  Live RF Communications Scanner")
    print("   Maritime & Aviation Voice Isolation Demo")
    print("=" * 60)
    
    # Check SDRplay connection
    if not scanner.sdr.test_soapy_sdrplay():
        print("\n❌ SDRplay not detected. Please:")
        print("   1. Connect SDRplay RSPdx/RSPduo via USB")
        print("   2. Verify SoapySDR installation: brew install soapysdr")
        print("   3. Install SDRplay module: brew install soapysdrplay")
        return False
    
    print(f"\n🎯 Select scan type:")
    print("   1. Quick demo (3 key frequencies)")
    print("   2. Full maritime scan")
    print("   3. Full aviation scan")
    print("   4. Single frequency")
    
    try:
        choice = input("\nChoice (1-4): ").strip()
        
        if choice == '1':
            scanner.demo_scan()
        elif choice == '2':
            scanner.maritime_scan()
        elif choice == '3':
            scanner.aviation_scan()
        elif choice == '4':
            freq_mhz = float(input("Frequency (MHz): "))
            duration = int(input("Duration (seconds, default 30): ") or "30")
            scanner.scan_frequency(f"Custom {freq_mhz}MHz", freq_mhz * 1e6, duration)
        else:
            print("Invalid choice")
            return False
            
        return True
        
    except KeyboardInterrupt:
        print("\n👋 Scan interrupted")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)