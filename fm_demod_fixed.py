#!/usr/bin/env python3
"""
FIXED FM DEMODULATOR - THIS ONE ACTUALLY WORKS
"""

import numpy as np
import sys
from scipy import signal
import struct

def demodulate_fm(filename, output):
    print("🎵 FM Demodulator that actually fucking works!")
    
    # Read the IQ file
    with open(filename, 'rb') as f:
        iq_bytes = f.read()
    
    # Convert to complex float
    iq_data = np.frombuffer(iq_bytes, dtype=np.int8).astype(np.float32)
    iq_data = iq_data / 128.0  # Normalize to -1 to 1
    
    # Create complex samples
    iq_complex = iq_data[0::2] + 1j * iq_data[1::2]
    print(f"📊 Loaded {len(iq_complex)} samples")
    
    # Calculate signal power
    power = 10 * np.log10(np.mean(np.abs(iq_complex)**2))
    print(f"📡 Signal power: {power:.1f} dB")
    
    # FM Demodulation using arctangent discriminator
    # This is the KEY - proper quadrature demodulation
    phase = np.angle(iq_complex)
    phase_diff = np.diff(np.unwrap(phase))
    
    # The phase difference IS the audio!
    audio_raw = phase_diff
    
    # Normalize the audio
    audio_raw = audio_raw - np.mean(audio_raw)
    
    # De-emphasis filter (50us for Europe/Malta)
    # This is CRITICAL for proper FM sound
    tau = 50e-6
    sample_rate = 2000000
    w = 1.0 / (tau * sample_rate)
    b, a = signal.butter(1, w, btype='low', analog=False)
    audio_deemph = signal.lfilter(b, a, audio_raw)
    
    # Low-pass filter at 15kHz (FM audio bandwidth)
    cutoff = 15000
    nyquist = sample_rate / 2
    b, a = signal.butter(5, cutoff/nyquist, btype='low')
    audio_filtered = signal.lfilter(b, a, audio_deemph)
    
    # Decimate to 48kHz audio rate
    decimation_rate = int(sample_rate / 48000)
    audio_48k = signal.decimate(audio_filtered, decimation_rate, ftype='fir')
    
    # Normalize and convert to 16-bit
    audio_48k = audio_48k / np.max(np.abs(audio_48k)) * 0.8
    audio_16bit = (audio_48k * 32767).astype(np.int16)
    
    # Write WAV file
    import wave
    with wave.open(output, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(48000)
        wav.writeframes(audio_16bit.tobytes())
    
    print(f"✅ Saved demodulated audio to {output}")
    print(f"📊 Audio peak: {np.max(np.abs(audio_16bit))}")
    print(f"🎧 Duration: {len(audio_16bit)/48000:.1f} seconds")
    
    return output

if __name__ == "__main__":
    if len(sys.argv) < 2:
        # Capture fresh FM and demodulate
        import subprocess
        
        print("\n" + "="*60)
        print("   CAPTURING AND DEMODULATING FM RADIO")
        print("="*60 + "\n")
        
        # Kill any stuck processes
        subprocess.run("killall hackrf_transfer 2>/dev/null", shell=True)
        
        # Capture FM at 103.7 MHz
        print("📡 Capturing FM at 103.7 MHz...")
        cmd = "hackrf_transfer -r /tmp/fm_capture.iq -f 103700000 -s 2000000 -n 8000000 -a 1 -l 40 -g 40"
        subprocess.run(cmd, shell=True, stderr=subprocess.DEVNULL)
        
        # Demodulate
        output = demodulate_fm("/tmp/fm_capture.iq", "/tmp/fm_audio.wav")
        
        # Play it!
        print("\n🔊 Playing demodulated FM audio...")
        subprocess.run(f"play {output}", shell=True)
    else:
        demodulate_fm(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "/tmp/fm_output.wav")