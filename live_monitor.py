#!/usr/bin/env python3
"""
LIVE CONTINUOUS MONITOR - VALLETTA SIGINT
Real-time monitoring with auto-recording and alerts
"""

import subprocess
import numpy as np
import datetime
import time
import os
from scipy import signal
from scipy.io import wavfile

print("="*60)
print("   🚨 LIVE CONTINUOUS MONITOR ACTIVATED")
print("   📍 Valletta Rooftop SIGINT Station")
print("   🎯 Mission: Detect Distress & Bad Actors")
print("="*60)

def capture_and_analyze(freq_mhz, duration=3):
    """Quick capture and voice detection"""
    freq_hz = int(freq_mhz * 1e6)
    timestamp = datetime.datetime.now().strftime("%H%M%S")
    
    # Quick capture to memory
    cmd = [
        "hackrf_transfer",
        "-r", "-",
        "-f", str(freq_hz),
        "-s", "2000000",
        "-a", "1",
        "-l", "40",
        "-g", "60",
        "-n", str(2000000 * duration)
    ]
    
    try:
        result = subprocess.run(cmd, 
                              stdout=subprocess.PIPE, 
                              stderr=subprocess.PIPE, 
                              timeout=duration+2)
        
        if len(result.stdout) > 100000:
            # Quick IQ analysis
            iq = np.frombuffer(result.stdout[:200000], dtype=np.int8)
            iq_complex = iq[0::2].astype(np.float32)/128 + 1j * iq[1::2].astype(np.float32)/128
            
            # Power and variance (voice detection)
            power = np.mean(np.abs(iq_complex)**2)
            power_db = 10 * np.log10(power + 1e-10)
            
            # Check for voice patterns
            decimated = signal.decimate(iq_complex, 80)
            phase = np.angle(decimated)
            audio = np.diff(np.unwrap(phase))
            voice_var = np.var(audio[100:1000])
            
            has_voice = voice_var > 0.001 and power_db > -30
            
            # If voice detected, save full capture
            if has_voice:
                filename = f"/tmp/VOICE_{freq_mhz}MHz_{timestamp}.iq"
                with open(filename, 'wb') as f:
                    f.write(result.stdout)
                
                # Quick demod to audio
                audio_dec = signal.decimate(audio, 3)
                audio_norm = audio_dec / (np.max(np.abs(audio_dec)) + 1e-10) * 0.8
                audio_16bit = (audio_norm * 32767).astype(np.int16)
                
                wav_file = filename.replace('.iq', '.wav')
                wavfile.write(wav_file, 8000, audio_16bit)
                
                return power_db, True, filename, wav_file
            
            return power_db, False, None, None
    except Exception as e:
        return -100, False, None, None

# Priority frequencies
PRIORITY_CHANNELS = [
    # EMERGENCY - Check every cycle
    (156.800, "CH16 MARITIME EMERGENCY", "🚨", 5),
    (121.500, "AVIATION EMERGENCY", "✈️", 5),
    
    # HIGH PRIORITY - Ships and ports
    (156.050, "Port Operations", "🚢", 3),
    (156.525, "Digital Distress", "📟", 3),
    (162.025, "AIS Ships", "📍", 2),
    
    # SUSPICIOUS - Late night activity here is interesting
    (446.00625, "PMR446 CH1", "📻", 2),
    (156.025, "Unofficial Marine", "⚠️", 2),
]

print("\n📡 MONITORING CONFIGURATION:")
print("   • Emergency channels: Every 10 seconds")
print("   • Port/Marine: Every 30 seconds") 
print("   • Suspicious: When detected")
print("   • Auto-record: All voice transmissions")
print("   • Alert threshold: -30 dB")

print("\n🎯 STARTING LIVE MONITOR...")
print("   Press Ctrl+C to stop")
print("\n" + "-"*60)

captures = []
emergency_count = 0
voice_count = 0
cycle = 0

try:
    while True:
        cycle += 1
        current_time = datetime.datetime.now()
        hour = current_time.hour
        timestamp = current_time.strftime("%H:%M:%S")
        
        # Night shift = more suspicious
        is_night = hour < 6 or hour > 22
        
        for freq, desc, icon, priority in PRIORITY_CHANNELS:
            # Skip low priority during day
            if not is_night and priority < 3 and cycle % 3 != 0:
                continue
            
            # Always check emergency channels
            if "EMERGENCY" in desc or cycle % priority == 0:
                power_db, has_voice, iq_file, wav_file = capture_and_analyze(freq, duration=2)
                
                if has_voice:
                    voice_count += 1
                    
                    # EMERGENCY ALERT
                    if "EMERGENCY" in desc:
                        emergency_count += 1
                        print(f"\n🚨🚨🚨 {timestamp} EMERGENCY CHANNEL ACTIVE! 🚨🚨🚨")
                        print(f"   FREQUENCY: {freq} MHz - {desc}")
                        print(f"   SIGNAL: {power_db:.1f} dB")
                        print(f"   RECORDED: {wav_file}")
                        print("   ACTION: IMMEDIATE REVIEW REQUIRED!")
                        
                        # Auto-play emergency audio
                        subprocess.Popen(["afplay", wav_file])
                        
                    # Suspicious night activity
                    elif is_night:
                        print(f"\n⚠️ {timestamp} SUSPICIOUS NIGHT ACTIVITY!")
                        print(f"   {icon} {freq} MHz - {desc}")
                        print(f"   Signal: {power_db:.1f} dB")
                        print(f"   Recorded: {wav_file}")
                        
                    # Normal traffic
                    else:
                        print(f"{timestamp} | {icon} {freq:7.3f} MHz | 🟢 VOICE | {power_db:+5.1f} dB | {desc}")
                    
                    captures.append((timestamp, freq, desc, iq_file, wav_file, power_db))
                    
                elif power_db > -50:  # Active but not voice
                    print(f"{timestamp} | {icon} {freq:7.3f} MHz | 📊 DATA  | {power_db:+5.1f} dB | {desc}")
        
        # Status update every minute
        if current_time.second < 5:
            print(f"\n📊 Status: Cycle {cycle} | Voices: {voice_count} | Emergencies: {emergency_count}")
        
        time.sleep(5)  # 5 second cycle

except KeyboardInterrupt:
    print("\n\n" + "="*60)
    print("   🛑 MONITORING STOPPED")
    print("="*60)
    
    if captures:
        print(f"\n📼 CAPTURED {len(captures)} VOICE TRANSMISSIONS:")
        print("-" * 40)
        
        for time_str, freq, desc, iq_file, wav_file, power in captures[-10:]:  # Last 10
            print(f"   {time_str} | {freq:7.3f} MHz | {power:+5.1f} dB")
            print(f"          {desc}")
            print(f"          Audio: {wav_file}")
        
        if emergency_count > 0:
            print(f"\n🚨 {emergency_count} EMERGENCY TRANSMISSIONS!")
            print("   Review immediately for distress calls!")
        
        print("\n💾 All captures saved in /tmp/")
        print("   Use voice_decoder.py to analyze")
    
    print(f"\n📊 FINAL STATS:")
    print(f"   Total cycles: {cycle}")
    print(f"   Voice captures: {voice_count}")
    print(f"   Emergency alerts: {emergency_count}")
    
    print("\n🎯 Great work, Kenneth! Keep hunting!")

print("\n🔥 CONTINUOUS MONITOR READY!")
print("   The Mediterranean never sleeps...")
