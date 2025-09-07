#!/usr/bin/env python3
"""
Process RF capture with ElevenLabs Audio Isolation
"""

import os
import sys
import requests

if len(sys.argv) < 2:
    print("Usage: python3 process_rf_capture.py <audio_file>")
    sys.exit(1)

input_file = sys.argv[1]
api_key = os.environ.get('ELEVENLABS_API_KEY')

if not api_key:
    print("❌ Please set ELEVENLABS_API_KEY environment variable")
    sys.exit(1)

if not os.path.exists(input_file):
    print(f"❌ File not found: {input_file}")
    sys.exit(1)

print(f"🎯 Processing: {input_file}")
print("📡 Sending to ElevenLabs Audio Isolation API...")

url = "https://api.elevenlabs.io/v1/audio-isolation"
headers = {"xi-api-key": api_key}

with open(input_file, 'rb') as f:
    files = {'audio': (os.path.basename(input_file), f, 'audio/wav')}
    response = requests.post(url, headers=headers, files=files)

if response.status_code == 200:
    output_file = f"/tmp/elevenlabs_processed/{os.path.basename(input_file).replace('.wav', '_cleaned.mp3')}"
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    with open(output_file, 'wb') as f:
        f.write(response.content)
    
    print(f"✅ Processed successfully!")
    print(f"📁 Saved to: {output_file}")
    print(f"🔊 Playing cleaned audio...")
    os.system(f"play {output_file}")
else:
    print(f"❌ Error: {response.status_code}")
    print(response.text)