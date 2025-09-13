#!/usr/bin/env python3
"""
Demodulate and play captured IQ files
Works with FM and marine NFM signals
"""

import numpy as np
import scipy.signal as signal
from scipy.io import wavfile
import sys
import os

def demodulate_fm(iq_file, output_wav, sample_rate=2000000, is_narrow=False):
    """Demodulate FM/NFM from IQ file"""
    
    print(f"📡 Demodulating {iq_file}...")
    print(f"   Sample rate: {sample_rate/1e6:.1f} MHz")
    print(f"   Mode: {'NFM' if is_narrow else 'WFM'}")
    
    # Read IQ data (only first 10 seconds to avoid memory issues)
    file_size = os.path.getsize(iq_file)
    samples_to_read = min(sample_rate * 10, file_size // 2)  # 10 seconds max
    
    print(f"   Reading {samples_to_read} samples ({samples_to_read/sample_rate:.1f} seconds)")
    
    with open(iq_file, 'rb') as f:
        raw_data = f.read(samples_to_read * 2)  # 2 bytes per complex sample
    
    # Convert to complex IQ
    iq_data = np.frombuffer(raw_data, dtype=np.int8)
    iq_complex = iq_data[0::2] + 1j * iq_data[1::2]
    iq_complex = iq_complex.astype(np.float32) / 128.0
    
    print(f"   Loaded {len(iq_complex)} complex samples")
    
    # FM demodulation
    phase = np.angle(iq_complex)
    demod = np.diff(np.unwrap(phase))
    
    # Normalize
    demod = demod / np.max(np.abs(demod) + 1e-10)
    
    if is_narrow:
        # NFM - decimation to 48kHz
        audio_rate = 48000
        decimation = int(sample_rate / audio_rate)
    else:
        # WFM - higher audio rate
        audio_rate = 48000
        decimation = int(sample_rate / audio_rate)
    
    print(f"   Decimating by {decimation} to {audio_rate} Hz")
    
    # Low-pass filter before decimation
    nyquist = sample_rate / 2
    if is_narrow:
        cutoff = 12500  # 12.5 kHz for NFM
    else:
        cutoff = 75000  # 75 kHz for WFM
    
    if cutoff < nyquist:
        sos = signal.butter(8, cutoff/nyquist, btype='low', output='sos')
        demod = signal.sosfilt(sos, demod)
    
    # Decimate
    if decimation > 1:
        demod = signal.decimate(demod, decimation, ftype='fir')
    
    # De-emphasis (50µs for Europe)
    if not is_narrow:
        tau = 50e-6
        b, a = signal.bilinear([tau], [tau, 1], fs=audio_rate)
        demod = signal.lfilter(b, a, demod)
    
    # Convert to 16-bit audio
    demod = demod * 0.8  # Prevent clipping
    demod = np.clip(demod, -1, 1)
    audio = (demod * 32767).astype(np.int16)
    
    # Save WAV
    wavfile.write(output_wav, audio_rate, audio)
    
    print(f"✅ Saved to {output_wav}")
    print(f"   Duration: {len(audio)/audio_rate:.1f} seconds")
    
    return output_wav

def main():
    print("="*60)
    print("   🎧 IQ FILE DEMODULATOR")
    print("   📍 Valletta, Malta")
    print("="*60)
    
    # Check for IQ files
    iq_files = [
        ("marine_ch16.iq", 2000000, True, "Marine VHF Channel 16"),
        ("/tmp/fm_capture.iq", 2000000, False, "FM Radio"),
        ("/tmp/valletta_test.iq", 2000000, False, "Test capture"),
    ]
    
    found_files = []
    for filename, rate, narrow, description in iq_files:
        if os.path.exists(filename):
            size_mb = os.path.getsize(filename) / 1024 / 1024
            found_files.append((filename, rate, narrow, description, size_mb))
            print(f"   ✅ Found: {filename} ({size_mb:.1f} MB) - {description}")
    
    if not found_files:
        print("\n❌ No IQ files found!")
        print("\nCapture a signal first:")
        print("   hackrf_transfer -r test.iq -f 103700000 -s 2000000 -n 4000000")
        return
    
    print(f"\n🎯 Processing {len(found_files)} file(s)...")
    
    for filename, rate, narrow, description, size_mb in found_files:
        output = filename.replace('.iq', '.wav')
        print(f"\n📻 {description}:")
        
        try:
            demodulate_fm(filename, output, rate, narrow)
            
            # Try to play
            print("\n🔊 Playing audio...")
            os.system(f"afplay {output} 2>/dev/null || open {output} 2>/dev/null")
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    print("\n" + "="*60)
    print("   ✅ Demodulation complete!")
    print("   WAV files created - open them to listen")
    print("="*60)

if __name__ == "__main__":
    main()
