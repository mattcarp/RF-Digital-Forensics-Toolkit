#!/usr/bin/env python3
"""
Enhanced Voice Decoder with Multiple Demodulation Modes
Tries different techniques to extract intelligible audio
"""

import numpy as np
from scipy import signal
from scipy.io import wavfile
import os

print("="*60)
print("   🔧 ENHANCED VOICE DECODER")
print("   📍 Trying multiple demodulation techniques")
print("="*60)

def try_wideband_fm(iq_complex, name):
    """Try WFM demodulation (for stronger signals)"""
    print(f"\n   🎯 Trying Wideband FM for {name}...")
    
    # Decimate less for wideband
    decimated = signal.decimate(iq_complex, 20)
    
    # FM demod
    phase = np.angle(decimated)
    demod = np.diff(np.unwrap(phase))
    
    # Less aggressive filtering
    audio = signal.decimate(demod, 5)
    
    # Normalize
    audio = audio / (np.max(np.abs(audio)) + 1e-10) * 0.8
    audio_16bit = (audio * 32767).astype(np.int16)
    
    output = f"/tmp/{name}_WFM.wav"
    wavfile.write(output, 20000, audio_16bit)
    print(f"      Saved: {output}")
    return output

def try_am_demodulation(iq_complex, name):
    """Try AM demodulation (some PMR radios use AM)"""
    print(f"\n   🎯 Trying AM demodulation for {name}...")
    
    # Simple AM: just take magnitude
    decimated = signal.decimate(iq_complex, 40)
    am_demod = np.abs(decimated)
    
    # Remove DC
    am_demod = am_demod - np.mean(am_demod)
    
    # Audio filter
    b, a = signal.butter(4, [300/12500, 3000/12500], 'band')
    audio = signal.lfilter(b, a, am_demod)
    
    # Resample
    audio = signal.resample(audio, int(len(audio) * 4))
    
    # Normalize
    audio = audio / (np.max(np.abs(audio)) + 1e-10) * 0.8
    audio_16bit = (audio * 32767).astype(np.int16)
    
    output = f"/tmp/{name}_AM.wav"
    wavfile.write(output, 48000, audio_16bit)
    print(f"      Saved: {output}")
    return output

def try_usb_demodulation(iq_complex, name):
    """Try USB (upper sideband) demodulation"""
    print(f"\n   🎯 Trying USB demodulation for {name}...")
    
    # Shift frequency and filter
    decimated = signal.decimate(iq_complex, 80)
    
    # USB demod: real part after shifting
    t = np.arange(len(decimated)) / 25000
    shift_signal = np.exp(1j * 2 * np.pi * 1500 * t)  # Shift by 1.5kHz
    shifted = decimated * shift_signal
    
    audio = np.real(shifted)
    
    # Filter
    b, a = signal.butter(4, 3000/12500, 'low')
    audio = signal.lfilter(b, a, audio)
    
    # Resample
    audio = signal.resample(audio, int(len(audio) * 1.92))
    
    # Normalize  
    audio = audio / (np.max(np.abs(audio)) + 1e-10) * 0.8
    audio_16bit = (audio * 32767).astype(np.int16)
    
    output = f"/tmp/{name}_USB.wav"
    wavfile.write(output, 48000, audio_16bit)
    print(f"      Saved: {output}")
    return output

def apply_squelch(audio, threshold=0.01):
    """Remove quiet parts (squelch)"""
    # Calculate envelope
    envelope = np.abs(signal.hilbert(audio))
    
    # Create mask
    mask = envelope > threshold
    
    # Expand mask to avoid cutting words
    mask = signal.convolve(mask, np.ones(1000), mode='same') > 0
    
    # Apply mask
    audio_squelched = audio * mask
    
    return audio_squelched

# Process our captures
captures = [
    "/tmp/voice_446.00625MHz_225101.iq",
    "/tmp/voice_446.01875MHz_225104.iq", 
    "/tmp/voice_446.03125MHz_225107.iq"
]

print("\n🔍 TRYING DIFFERENT DEMODULATION MODES:")
print("-" * 40)

for i, iq_file in enumerate(captures, 1):
    if os.path.exists(iq_file):
        print(f"\n📻 PROCESSING CAPTURE #{i}: {iq_file}")
        
        # Load IQ data
        with open(iq_file, 'rb') as f:
            raw = f.read()
        
        iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
        iq_complex = iq[0::2] + 1j * iq[1::2]
        
        # Try different modes
        wfm_file = try_wideband_fm(iq_complex, f"capture{i}")
        am_file = try_am_demodulation(iq_complex, f"capture{i}")
        usb_file = try_usb_demodulation(iq_complex, f"capture{i}")
        
        # Also try with frequency offset correction
        print(f"\n   🎯 Trying with frequency offset correction...")
        
        # Estimate and correct frequency offset
        fft = np.fft.fft(iq_complex[:10000])
        freqs = np.fft.fftfreq(10000, 1/2000000)
        peak_idx = np.argmax(np.abs(fft))
        offset = freqs[peak_idx]
        
        if abs(offset) > 1000:  # Significant offset
            print(f"      Detected {offset:.0f} Hz offset, correcting...")
            t = np.arange(len(iq_complex)) / 2000000
            iq_corrected = iq_complex * np.exp(-1j * 2 * np.pi * offset * t)
            
            # Try NBFM with corrected signal
            decimated = signal.decimate(iq_corrected, 80)
            phase = np.angle(decimated)
            audio = np.diff(np.unwrap(phase))
            
            # Apply squelch
            audio = apply_squelch(audio)
            
            # Save
            audio = signal.resample(audio, int(len(audio) * 1.92))
            audio = audio / (np.max(np.abs(audio)) + 1e-10) * 0.8
            audio_16bit = (audio * 32767).astype(np.int16)
            
            output = f"/tmp/capture{i}_corrected.wav"
            wavfile.write(output, 48000, audio_16bit)
            print(f"      Saved: {output}")

print("\n" + "="*60)
print("   🎧 TESTING AUDIO PLAYBACK")
print("="*60)

print("\n🔊 Playing all versions (listen for voices!)...")

import subprocess
import time

modes = ["WFM", "AM", "USB", "corrected"]

for i in range(1, 4):
    for mode in modes:
        file = f"/tmp/capture{i}_{mode}.wav"
        if os.path.exists(file):
            print(f"\n   Playing Capture {i} - {mode} mode...")
            proc = subprocess.Popen(["afplay", "-t", "2", file])
            time.sleep(2.5)
            proc.terminate()

print("\n💡 WHICH ONE HAD VOICES?")
print("   If still white noise, the signals might be:")
print("   • Digital (DMR/dPMR) - need different decoder")
print("   • Encrypted - would sound like noise")
print("   • Too weak - need better antenna position")
print("   • Wrong frequency - we're off by a few kHz")

print("\n🎯 LET'S GO FOR THE SURE THING:")
print("   Marine Channel 16 (156.8 MHz) is ALWAYS active!")
print("   Want to try that next?")
