#!/usr/bin/env python3
"""
Voice Decoder and Translator
Converts captured IQ to audio and identifies language
"""

import numpy as np
from scipy import signal
from scipy.io import wavfile
import subprocess
import os

print("="*60)
print("   🗣️ VOICE INTERCEPT DECODER")
print("   📍 Valletta SIGINT Station")
print("="*60)

# The three captures we got
captures = [
    ("/tmp/voice_446.00625MHz_225101.iq", "PMR446 CH1", 446.00625),
    ("/tmp/voice_446.01875MHz_225104.iq", "PMR446 CH2", 446.01875),
    ("/tmp/voice_446.03125MHz_225107.iq", "PMR446 CH3", 446.03125),
]

def demodulate_nbfm(iq_file, freq_mhz):
    """Demodulate narrow-band FM (for walkie-talkies)"""
    try:
        with open(iq_file, 'rb') as f:
            raw = f.read()
        
        print(f"   📊 Processing {len(raw)/1e6:.1f} MB of IQ data...")
        
        # Convert to complex IQ
        iq = np.frombuffer(raw, dtype=np.int8).astype(np.float32) / 128.0
        iq_complex = iq[0::2] + 1j * iq[1::2]
        
        # Calculate signal strength
        power = np.mean(np.abs(iq_complex)**2)
        power_db = 10 * np.log10(power + 1e-10)
        print(f"   💪 Signal strength: {power_db:.1f} dB")
        
        # NBFM demodulation
        # 1. Low-pass filter to 12.5 kHz (narrow band)
        decimation_rate = 80  # 2MHz to 25kHz
        iq_filtered = signal.decimate(iq_complex, decimation_rate, ftype='fir')
        
        # 2. FM demodulation using phase difference
        phase = np.angle(iq_filtered)
        audio = np.diff(np.unwrap(phase))
        
        # 3. Audio filtering (300-3000 Hz for voice)
        audio_rate = 25000
        b_hp, a_hp = signal.butter(2, 300/(audio_rate/2), 'high')
        b_lp, a_lp = signal.butter(2, 3000/(audio_rate/2), 'low')
        audio = signal.lfilter(b_hp, a_hp, audio)
        audio = signal.lfilter(b_lp, a_lp, audio)
        
        # 4. Resample to standard audio rate
        audio_resampled = signal.resample(audio, int(len(audio) * 48000 / audio_rate))
        
        # 5. Normalize and save
        audio_norm = audio_resampled / (np.max(np.abs(audio_resampled)) + 1e-10) * 0.8
        audio_16bit = (audio_norm * 32767).astype(np.int16)
        
        output_file = iq_file.replace('.iq', '_decoded.wav')
        wavfile.write(output_file, 48000, audio_16bit)
        
        print(f"   ✅ Saved: {output_file}")
        print(f"   ⏱️ Duration: {len(audio_16bit)/48000:.1f} seconds")
        
        return output_file
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return None

print("\n🎯 DECODING INTERCEPTED VOICES:")
print("-" * 40)

decoded_files = []

for iq_file, description, freq in captures:
    if os.path.exists(iq_file):
        print(f"\n📡 {freq} MHz - {description}")
        wav_file = demodulate_nbfm(iq_file, freq)
        if wav_file:
            decoded_files.append((wav_file, description, freq))
            
            # Try to play it
            print("   🔊 Playing audio...")
            subprocess.run(["afplay", wav_file], 
                         stdout=subprocess.PIPE, 
                         stderr=subprocess.PIPE,
                         timeout=3)
    else:
        print(f"\n❌ File not found: {iq_file}")

print("\n" + "="*60)
print("   📊 DECODING COMPLETE")
print("="*60)

if decoded_files:
    print(f"\n✅ Successfully decoded {len(decoded_files)} voice transmissions!")
    
    print("\n🗣️ INTERCEPTED COMMUNICATIONS:")
    for wav_file, desc, freq in decoded_files:
        print(f"\n   📻 {freq} MHz - {desc}")
        print(f"      Audio: {wav_file}")
    
    print("\n🌍 LANGUAGE IDENTIFICATION:")
    print("   Expected in Malta:")
    print("   • Maltese (most likely for local comms)")
    print("   • English (business/maritime)")  
    print("   • Italian (close proximity)")
    print("   • Arabic (North African connections)")
    
    print("\n🔍 INTELLIGENCE ANALYSIS:")
    print("   PMR446 channels are used by:")
    print("   • Hotels and restaurants")
    print("   • Construction sites")
    print("   • Security teams")
    print("   • Delivery services")
    print("   • Port workers")
    print("   • ...or people trying to avoid monitored channels")
    
    print("\n⚠️ SUSPICIOUS INDICATORS TO LISTEN FOR:")
    print("   • Coded language or numbers")
    print("   • Mentions of vessels or cargo")
    print("   • Unusual timing (late night activity)")
    print("   • Non-local accents")
    print("   • Switching languages mid-conversation")
    
    print("\n💡 NEXT STEPS:")
    print("   1. Run voice through speech-to-text")
    print("   2. Translate if not in English")
    print("   3. Monitor same channels at different times")
    print("   4. Cross-reference with ship movements")
    print("   5. Build voice fingerprint database")
else:
    print("\n❌ No files were successfully decoded")
    print("   The signals might be:")
    print("   • Digital (DMR/dPMR) instead of analog")
    print("   • Encrypted")
    print("   • Too weak to decode properly")

print("\n🎯 PRO TIP: Best voice intercept times in Malta:")
print("   • 07:00-09:00 - Morning shift changes")
print("   • 12:00-13:00 - Lunch coordination")
print("   • 17:00-19:00 - Evening activities")
print("   • 22:00-02:00 - Suspicious activity window")

print("\n🔥 Keep hunting, Kenneth! Every voice tells a story!")
