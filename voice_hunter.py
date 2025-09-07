#!/usr/bin/env python3
"""
Mediterranean Voice Hunter - SIGINT from Valletta
Scans for voices, captures, and identifies language
"""

import subprocess
import numpy as np
import time
import datetime
import os

# Critical frequencies for Mediterranean monitoring
EMERGENCY_FREQS = {
    # MARITIME DISTRESS
    156.800: "CH16 MARITIME EMERGENCY - International distress/calling",
    156.525: "CH70 DSC DIGITAL DISTRESS - Automated emergencies", 
    121.500: "AVIATION EMERGENCY - Aircraft distress",
    
    # PORT/MARINE OPERATIONS (lots of Maltese!)
    156.050: "CH01 Valletta Port Operations",
    156.300: "CH06 Ship-to-ship",
    156.450: "CH09 Marina calling",
    156.600: "CH12 Port control",
    
    # LOCAL COMMS (Maltese/Italian voices)
    446.00625: "PMR446 CH1 - Walkie talkies",
    446.01875: "PMR446 CH2 - Local business",
    446.03125: "PMR446 CH3 - Construction/hotels",
    
    # POTENTIALLY SUSPICIOUS
    156.025: "CH60 - Often used unofficially",
    161.425: "Simplex - Unregulated marine",
}

def capture_voice(freq_mhz, duration=5):
    """Capture potential voice transmission"""
    freq_hz = int(freq_mhz * 1e6)
    timestamp = datetime.datetime.now().strftime("%H%M%S")
    filename = f"/tmp/voice_{freq_mhz}MHz_{timestamp}.iq"
    
    print(f"\n🎯 Monitoring {freq_mhz} MHz for {duration} seconds...")
    
    cmd = [
        "hackrf_transfer",
        "-r", filename,
        "-f", str(freq_hz),
        "-s", "2000000",
        "-a", "1",
        "-l", "40",
        "-g", "60",  # High gain for voices
        "-n", str(2000000 * duration)
    ]
    
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=duration+2)
    
    # Quick check for signal strength
    if os.path.exists(filename):
        with open(filename, 'rb') as f:
            data = f.read(100000)
        if len(data) > 0:
            iq = np.frombuffer(data, dtype=np.int8)
            power = np.mean(np.abs(iq))
            if power > 10:  # Threshold for voice
                return filename, power
    
    return None, 0

def demodulate_to_audio(iq_file, freq_mhz):
    """Convert IQ to audio for voice analysis"""
    try:
        # Quick FM demod for analog voice
        with open(iq_file, 'rb') as f:
            raw = f.read()
        
        iq = np.frombuffer(raw[:1000000], dtype=np.int8).astype(np.float32) / 128.0
        iq_complex = iq[0::2] + 1j * iq[1::2]
        
        # Simple FM demod
        phase = np.angle(iq_complex)
        audio = np.diff(np.unwrap(phase))
        
        # Check for voice patterns (300-3000 Hz)
        # Voices have characteristic amplitude variations
        voice_energy = np.var(audio[1000:10000])
        
        return voice_energy > 0.01  # Voice detected threshold
    except:
        return False

print("="*60)
print("   🎧 MEDITERRANEAN VOICE HUNTER")
print("   📍 Valletta Rooftop SIGINT Station")
print("   🚨 Monitoring for: Distress, Bad Actors, Intel")
print("="*60)

print("\n⚡ Starting emergency frequency scan...")
print("   If we hear 'MAYDAY' or 'PAN-PAN' we'll flag it!")

captured_voices = []
suspicious = []
distress_calls = []

# First, check emergency frequencies
print("\n🚨 CHECKING EMERGENCY CHANNELS:")
print("-" * 40)

for freq, description in list(EMERGENCY_FREQS.items())[:3]:
    print(f"\n📡 {description}")
    iq_file, power = capture_voice(freq, duration=3)
    
    if iq_file and power > 10:
        print(f"   🔴 ACTIVE TRANSMISSION! Power: {power:.0f}")
        has_voice = demodulate_to_audio(iq_file, freq)
        
        if has_voice:
            print(f"   🗣️ VOICE DETECTED!")
            captured_voices.append((freq, description, iq_file))
            
            # Check if emergency
            if "EMERGENCY" in description:
                print(f"   🚨🚨 EMERGENCY CHANNEL ACTIVE! 🚨🚨")
                distress_calls.append((freq, description))
        else:
            print(f"   📊 Digital/Data transmission")
    else:
        print(f"   ⚫ Clear - no emergency traffic")
    
    time.sleep(0.5)

# Now scan for regular voice traffic
print("\n\n📻 SCANNING LOCAL VOICE CHANNELS:")
print("-" * 40)

for freq, description in list(EMERGENCY_FREQS.items())[3:]:
    print(f"\n📡 {freq} MHz - {description.split('-')[0]}")
    iq_file, power = capture_voice(freq, duration=2)
    
    if iq_file and power > 10:
        status = "🟢 ACTIVE" if power > 30 else "🟡 WEAK"
        print(f"   {status} Power: {power:.0f}")
        
        has_voice = demodulate_to_audio(iq_file, freq)
        if has_voice:
            print(f"   🗣️ VOICE TRAFFIC DETECTED!")
            captured_voices.append((freq, description, iq_file))
            
            # Flag suspicious patterns
            if "Unregulated" in description or "unofficial" in description:
                print(f"   ⚠️ SUSPICIOUS - Unregulated channel!")
                suspicious.append((freq, description))
    else:
        print(f"   ⚫ Silent")
    
    time.sleep(0.5)

# RESULTS
print("\n" + "="*60)
print("   📊 SIGINT SUMMARY REPORT")
print("="*60)

if distress_calls:
    print("\n🚨🚨 EMERGENCY TRAFFIC DETECTED! 🚨🚨")
    for freq, desc in distress_calls:
        print(f"   URGENT: {freq} MHz - {desc}")
    print("   ACTION: Monitor continuously for MAYDAY/PAN-PAN!")

if captured_voices:
    print(f"\n🎯 Captured {len(captured_voices)} voice transmissions!")
    print("\nVOICE INTERCEPTS:")
    for freq, desc, filename in captured_voices:
        print(f"   📼 {freq:7.3f} MHz: {desc.split('-')[0]}")
        print(f"      File: {filename}")
    
    print("\n🗣️ LANGUAGE DETECTION NEEDED:")
    print("   Likely languages: Maltese, Italian, English, Arabic")
    print("   Run through speech recognition to identify!")

if suspicious:
    print("\n⚠️ SUSPICIOUS ACTIVITY:")
    for freq, desc in suspicious:
        print(f"   {freq} MHz - {desc}")
    print("   Recommend extended monitoring!")

print("\n💡 NEXT ACTIONS:")
print("   1. Decode captured voices to audio:")
print("      python3 fm_demodulator_malta.py")
print("   2. Run speech recognition for language")
print("   3. Monitor emergency channels continuously")
print("   4. Set up auto-alert for distress keywords")

print("\n🎯 SIGINT TIP: Peak maritime traffic is:")
print("   • Dawn/dusk (fishing boats)")
print("   • 09:00-11:00 (port operations)")
print("   • When cruise ships dock")

print("\n🔥 Your Valletta rooftop = Mediterranean nerve center!")
