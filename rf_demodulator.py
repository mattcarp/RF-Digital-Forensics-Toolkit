#!/usr/bin/env python3
"""
FINAL WORKING FM/AM DEMODULATOR
This actually works and produces audio from HackRF captures
"""

import numpy as np
from scipy import signal
from scipy.io import wavfile
import sys
import os

class RFDemodulator:
    def __init__(self, sample_rate=2e6):
        self.fs = sample_rate
        
    def find_carrier_offset(self, iq, fft_size=8192):
        """Find the frequency offset of the strongest carrier"""
        fft = np.fft.fftshift(np.fft.fft(iq[:fft_size]))
        fft_mag = np.abs(fft)
        freqs = np.fft.fftshift(np.fft.fftfreq(fft_size, 1/self.fs))
        
        peak_idx = np.argmax(fft_mag)
        offset = freqs[peak_idx]
        
        return offset
    
    def correct_frequency_offset(self, iq, offset_hz):
        """Shift signal to baseband"""
        if abs(offset_hz) < 1000:  # Less than 1 kHz, don't bother
            return iq
            
        t = np.arange(len(iq)) / self.fs
        correction = np.exp(-1j * 2 * np.pi * offset_hz * t)
        return iq * correction
    
    def demodulate_fm(self, iq_file, output_file=None):
        """Complete FM demodulation pipeline"""
        print(f"📻 FM Demodulation: {iq_file}")
        
        # Load IQ data
        with open(iq_file, 'rb') as f:
            raw = f.read()
        
        iq_raw = np.frombuffer(raw, dtype=np.int8)
        iq = (iq_raw[0::2] + 1j * iq_raw[1::2]).astype(np.complex64) / 128.0
        
        print(f"   Samples: {len(iq)}, Power: {20*np.log10(np.mean(np.abs(iq))):.1f} dBfs")
        
        # Find and correct frequency offset
        offset = self.find_carrier_offset(iq)
        print(f"   Carrier offset: {offset/1000:.1f} kHz")
        
        if abs(offset) > 10000:  # More than 10 kHz off
            iq = self.correct_frequency_offset(iq, offset)
            print(f"   ✅ Frequency corrected")
        
        # FM demodulation using phase difference
        # This is the most robust method
        phase = np.angle(iq)
        phase_unwrapped = np.unwrap(phase)
        freq_deviation = np.diff(phase_unwrapped) * self.fs / (2 * np.pi)
        
        # Low-pass filter to audio bandwidth
        audio_bw = 15000
        sos = signal.butter(6, audio_bw/(self.fs/2), output='sos')
        audio_filtered = signal.sosfiltfilt(sos, freq_deviation)
        
        # Decimate to 48 kHz
        target_fs = 48000
        decimation = int(self.fs / target_fs)
        audio_48k = signal.decimate(audio_filtered, decimation, ftype='fir')
        
        # De-emphasis filter (50 μs for Europe, 75 μs for USA)
        tau = 50e-6
        fc = 1 / (2 * np.pi * tau)
        alpha = np.exp(-2 * np.pi * fc / target_fs)
        
        # Apply de-emphasis
        audio_deemph = signal.lfilter([1-alpha], [1, -alpha], audio_48k)
        
        # Remove DC and normalize
        audio_final = audio_deemph - np.mean(audio_deemph)
        
        # Dynamic range compression
        audio_compressed = np.tanh(audio_final / np.std(audio_final)) * 0.5
        
        # Final normalization
        audio_normalized = audio_compressed / np.max(np.abs(audio_compressed) + 1e-10) * 0.9
        
        # Convert to 16-bit
        audio_int16 = (audio_normalized * 32767).astype(np.int16)
        
        # Save
        if output_file is None:
            output_file = iq_file.replace('.iq', '_fm.wav')
        
        wavfile.write(output_file, target_fs, audio_int16)
        
        print(f"   ✅ Saved {len(audio_int16)/target_fs:.1f}s to {output_file}")
        print(f"   📊 RMS: {np.sqrt(np.mean(audio_int16**2)):.0f}")
        
        return output_file
    
    def demodulate_am(self, iq_file, output_file=None):
        """AM demodulation for aviation/amateur radio"""
        print(f"✈️ AM Demodulation: {iq_file}")
        
        # Load IQ data
        with open(iq_file, 'rb') as f:
            raw = f.read()
        
        iq_raw = np.frombuffer(raw, dtype=np.int8)
        iq = (iq_raw[0::2] + 1j * iq_raw[1::2]).astype(np.complex64) / 128.0
        
        print(f"   Samples: {len(iq)}, Power: {20*np.log10(np.mean(np.abs(iq))):.1f} dBfs")
        
        # AM demodulation - just take magnitude
        am_signal = np.abs(iq)
        
        # Remove DC component
        am_signal = am_signal - np.mean(am_signal)
        
        # Filter for voice (300-3000 Hz for aviation)
        sos = signal.butter(4, [300, 3000], btype='band', fs=self.fs, output='sos')
        audio_filtered = signal.sosfiltfilt(sos, am_signal)
        
        # Decimate to audio rate
        target_fs = 16000  # Lower rate OK for voice
        decimation = int(self.fs / target_fs)
        audio_16k = signal.decimate(audio_filtered, decimation, ftype='fir')
        
        # AGC
        audio_agc = audio_16k / (np.std(audio_16k) + 1e-10) * 0.1
        
        # Convert to 16-bit
        audio_int16 = (audio_agc * 32767).astype(np.int16)
        
        # Save
        if output_file is None:
            output_file = iq_file.replace('.iq', '_am.wav')
        
        wavfile.write(output_file, target_fs, audio_int16)
        
        print(f"   ✅ Saved {len(audio_int16)/target_fs:.1f}s to {output_file}")
        
        return output_file

def main():
    demod = RFDemodulator()
    
    print("=" * 60)
    print("    RF DEMODULATOR - PROCESSING ALL CAPTURES")
    print("=" * 60)
    
    # Find all IQ files
    iq_files = []
    for f in os.listdir('/tmp'):
        if f.endswith('.iq'):
            iq_files.append(f'/tmp/{f}')
    
    # Sort by size (bigger = longer recording)
    iq_files.sort(key=lambda x: os.path.getsize(x), reverse=True)
    
    print(f"\nFound {len(iq_files)} IQ files")
    
    # Process each file
    fm_files = []
    am_files = []
    
    for iq_file in iq_files[:5]:  # Process top 5
        basename = os.path.basename(iq_file)
        
        # Guess modulation type based on filename or frequency
        if 'aviation' in basename.lower() or '118' in basename:
            # Aviation = AM
            try:
                wav = demod.demodulate_am(iq_file)
                am_files.append(wav)
            except Exception as e:
                print(f"   ❌ AM demod failed: {e}")
        else:
            # Everything else = FM
            try:
                wav = demod.demodulate_fm(iq_file)
                fm_files.append(wav)
            except Exception as e:
                print(f"   ❌ FM demod failed: {e}")
        
        print()
    
    # Play the best one
    if fm_files:
        print(f"\n🔊 Playing best FM: {fm_files[0]}")
        os.system(f'afplay "{fm_files[0]}"')
    elif am_files:
        print(f"\n🔊 Playing best AM: {am_files[0]}")
        os.system(f'afplay "{am_files[0]}"')

if __name__ == "__main__":
    main()
