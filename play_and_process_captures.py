#!/usr/bin/env python3
"""
Play and process captured mission-critical audio
"""

import os
import subprocess
import glob
from datetime import datetime

def list_captures():
    """List all captured audio files"""
    captures = glob.glob("/tmp/MISSION_*.wav")
    captures.sort(key=os.path.getmtime, reverse=True)
    
    print("\n📻 CAPTURED MISSION-CRITICAL AUDIO FILES:")
    print("="*60)
    
    for i, capture in enumerate(captures, 1):
        size = os.path.getsize(capture) / 1024
        name = os.path.basename(capture)
        freq_name = name.replace("MISSION_", "").replace(".wav", "").split("_20")[0]
        print(f"{i}. {freq_name}")
        print(f"   File: {name}")
        print(f"   Size: {size:.1f} KB")
        print()
    
    return captures

def play_audio(audio_file):
    """Play audio file using afplay (macOS)"""
    print(f"\n▶️  Playing: {os.path.basename(audio_file)}")
    subprocess.run(['afplay', audio_file])

def process_with_elevenlabs(audio_file):
    """Process with ElevenLabs noise reduction"""
    try:
        from elevenlabs_direct import process_audio_with_elevenlabs
        
        output_file = audio_file.replace('.wav', '_CLEANED.mp3')
        print(f"\n🎯 Processing with ElevenLabs Audio Isolation...")
        
        result = process_audio_with_elevenlabs(audio_file, output_file)
        
        if result and os.path.exists(output_file):
            print(f"✨ CLEANED audio saved: {output_file}")
            print(f"▶️  Playing cleaned version...")
            subprocess.run(['afplay', output_file])
            return output_file
        else:
            print("⚠️  ElevenLabs processing failed")
            return None
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def main():
    captures = list_captures()
    
    if not captures:
        print("No captures found!")
        return
    
    print("\n🎧 OPTIONS:")
    print("1. Play raw captured audio")
    print("2. Process with ElevenLabs and play cleaned audio")
    print("3. Process ALL with ElevenLabs")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == "1":
        for i, capture in enumerate(captures, 1):
            print(f"\n[{i}/{len(captures)}]")
            play_audio(capture)
            input("Press Enter for next...")
            
    elif choice == "2":
        for i, capture in enumerate(captures, 1):
            print(f"\n[{i}/{len(captures)}]")
            print("🎧 RAW AUDIO:")
            play_audio(capture)
            
            if os.getenv('ELEVENLABS_API_KEY'):
                cleaned = process_with_elevenlabs(capture)
            else:
                print("⚠️  Set ELEVENLABS_API_KEY to enable noise reduction")
                
            input("Press Enter for next...")
            
    elif choice == "3":
        if not os.getenv('ELEVENLABS_API_KEY'):
            print("⚠️  Set ELEVENLABS_API_KEY first!")
            return
            
        for i, capture in enumerate(captures, 1):
            print(f"\n[{i}/{len(captures)}]")
            process_with_elevenlabs(capture)

if __name__ == "__main__":
    main()