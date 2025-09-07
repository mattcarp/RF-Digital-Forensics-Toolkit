#!/usr/bin/env python3
"""
Find and play the best RF captures we have
"""

import numpy as np
from scipy import signal
from scipy.io import wavfile
import os
import subprocess

def analyze_capture(filename):
    """Analyze an IQ capture file"""
    try:
        with open(filename, 'rb') as f:
            # Read first MB
            raw = f.read(min(1000000, os.path.getsize(filename)))
        
        if len(raw) < 1000:
            return None
            
        iq_raw = np.frombuffer(raw, dtype=np.int8)
        iq = (iq_raw[0::2] + 1j * iq_raw[1::2]).astype(np.float32) / 128.0
        
        power = 20*np.log10(np.mean(np.abs(iq)) + 1e-10)
        
        # Check modulation
        z = iq[:-1] * np.conj(iq[1:])
        phase_diff = np.angle(z)
        mod_depth = np.std(phase_diff)
        
        return {
            'file': filename,
            'power': power,
            'modulation': mod_depth,
            'samples': len(iq)
        }
    except:
        return None

def demod_best_fm(iq_file):
    """Demodulate the best FM capture"""
    print(f"\n📻 Demodulating {iq_file}...")
    
    with open(iq_file, 'rb') as f:
        raw = f.read()
    
    iq_raw = np.frombuffer(raw, dtype=np.int8)
    iq = (iq_raw[0::2] + 1j * iq_raw[1::2]).astype(np.float32) / 128.0
    
    # FM demod - simple but effective
    z = iq[:-1] * np.conj(iq[1:])
    demod = np.angle(z)
    
    # Filter and downsample
    # Simple moving average filter
    kernel_size = 40
    kernel = np.ones(kernel_size) / kernel_size
    filtered = np.convolve(demod, kernel, mode='valid')
    
    # Downsample
    audio = filtered[::kernel_size]
    
    # DC removal and normalize
    audio = audio - np.mean(audio)
    
    # AGC
    target_rms = 0.1
    rms = np.sqrt(np.mean(audio**2))
    if rms > 0:
        gain = target_rms / rms
        gain = np.clip(gain, 0.1, 20)
        audio *= gain
    
    # Soft clip
    audio = np.tanh(audio)
    
    # Save
    audio_int16 = (audio * 32767 * 0.8).astype(np.int16)
    output = '/tmp/best_fm.wav'
    wavfile.write(output, 48000, audio_int16)
    
    return output

print("=" * 50)
print("    RF CAPTURE ANALYZER")
print("=" * 50)

# Find all IQ files
iq_files = []
for f in os.listdir('/tmp'):
    if f.endswith('.iq'):
        path = f'/tmp/{f}'
        info = analyze_capture(path)
        if info:
            iq_files.append(info)

# Sort by power
iq_files.sort(key=lambda x: x['power'], reverse=True)

print("\n📡 Found captures:")
for info in iq_files[:10]:
    status = "✅" if info['modulation'] > 0.1 and info['modulation'] < 3 else "❌"
    print(f"{status} {os.path.basename(info['file']):30s} Power: {info['power']:6.1f} dBfs, Mod: {info['modulation']:.3f}")

# Find best FM candidate
best_fm = None
for info in iq_files:
    if 0.1 < info['modulation'] < 3 and info['power'] > -30:
        best_fm = info
        break

if best_fm:
    print(f"\n🎯 Best FM signal: {os.path.basename(best_fm['file'])}")
    print(f"   Power: {best_fm['power']:.1f} dBfs")
    print(f"   Modulation: {best_fm['modulation']:.3f}")
    
    wav_file = demod_best_fm(best_fm['file'])
    print(f"\n🔊 Playing {wav_file}...")
    subprocess.run(['afplay', wav_file])
else:
    print("\n❌ No good FM signals found in captures")
    print("The HackRF might be:")
    print("1. Not tuned to actual FM stations")
    print("2. Using wrong frequency calibration")
    print("3. Receiving too weak signals through walls")
