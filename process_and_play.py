#!/usr/bin/env python3
"""
Process captures with ElevenLabs and play before/after
"""
import os
import subprocess
import time

def process_with_elevenlabs(input_file, output_file):
    """Process audio with ElevenLabs API"""
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        print("❌ Set ELEVENLABS_API_KEY environment variable!")
        return False
    
    print(f"🚀 Processing with ElevenLabs...")
    
    cmd = [
        "curl", "-X", "POST",
        "https://api.elevenlabs.io/v1/audio-isolation",
        "-H", f"xi-api-key: {api_key}",
        "-F", f"audio=@{input_file}",
        "-o", output_file,
        "-s", "-w", "Status: %{http_code}"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if "Status: 200" in result.stdout:
        print(f"✅ Success! Processed audio saved")
        return True
    else:
        print(f"❌ Failed: {result.stdout}")
        return False

# Find the best capture to process
captures = [
    "/tmp/MISSION_MARITIME_DISTRESS_CH16_20250830_180658.wav",
    "/tmp/MISSION_VALLETTA_PORT_20250830_180720.wav",
    "/tmp/MISSION_SHIP_TO_SHIP_6_20250830_180740.wav"
]

for capture in captures:
    if os.path.exists(capture):
        print(f"\n{'='*60}")
        print(f"📻 Processing: {os.path.basename(capture)}")
        print("="*60)
        
        # Play BEFORE
        print("\n🔊 BEFORE (5 seconds of raw capture):")
        subprocess.run(["afplay", "-t", "5", capture])
        
        # Process with ElevenLabs
        output = capture.replace(".wav", "_CLEANED.mp3")
        
        if os.getenv("ELEVENLABS_API_KEY"):
            if process_with_elevenlabs(capture, output):
                time.sleep(2)
                
                # Play AFTER
                print("\n✨ AFTER (5 seconds of processed audio):")
                subprocess.run(["afplay", "-t", "5", output])
            else:
                print("⚠️  Processing failed")
        else:
            print("⚠️  No API key - can't process")
        
        break