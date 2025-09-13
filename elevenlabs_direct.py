#!/usr/bin/env python3
"""
DIRECT RF → ElevenLabs Pipeline
NO PREPROCESSING NEEDED! Just throw raw RF audio at it!
"""

import os
import subprocess
from pathlib import Path
import sys

def process_rf_direct(audio_file: Path, api_key: str = None):
    """
    Direct pipeline: Raw RF audio → ElevenLabs → clear output
    NO PREPROCESSING NEEDED!
    """
    
    if not api_key:
        api_key = os.getenv("ELEVENLABS_API_KEY")
        if not api_key:
            print("❌ Set ELEVENLABS_API_KEY environment variable!")
            return None
    
    output_dir = Path("/private/tmp/elevenlabs_processed")
    output_dir.mkdir(exist_ok=True)
    
    output_file = output_dir / f"{audio_file.stem}_elevenlabs.mp3"
    
    print(f"🚀 Processing: {audio_file.name}")
    print(f"   NO PREPROCESSING - Straight to ElevenLabs!")
    
    # Direct to ElevenLabs - no preprocessing!
    cmd = [
        "curl", "-X", "POST",
        "https://api.elevenlabs.io/v1/audio-isolation",
        "-H", f"xi-api-key: {api_key}",
        "-F", f"audio=@{audio_file}",
        "-F", "file_format=other",
        "-o", str(output_file),
        "-s", "-w", "Status: %{http_code}"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if "Status: 200" in result.stdout:
        print(f"✅ SUCCESS! Crystal clear audio saved to:")
        print(f"   {output_file}")
        return output_file
    else:
        print(f"❌ Failed: {result.stdout}")
        return None

def main():
    """Process all RF captures DIRECTLY through ElevenLabs"""
    
    api_key = os.getenv("ELEVENLABS_API_KEY", 
                       "sk_6030ad06f4e8d0c555b7ff7227c8c6077438c7985cf86ff5")
    
    # Find RF audio files
    patterns = [
        "/private/tmp/*.wav",
        "*.wav",
        "/private/tmp/VOICE_*.wav"
    ]
    
    audio_files = []
    for pattern in patterns:
        audio_files.extend(Path("/").glob(pattern.lstrip("/")))
        audio_files.extend(Path(".").glob(pattern))
    
    # Filter for files > 4.6 seconds (ElevenLabs requirement)
    valid_files = []
    for f in audio_files:
        if f.exists() and f.stat().st_size > 500000:  # Rough estimate
            valid_files.append(f)
    
    if not valid_files:
        print("No valid audio files found (need > 4.6 seconds)")
        return
    
    print("="*60)
    print("🎉 DIRECT RF → ELEVENLABS PIPELINE")
    print("NO PREPROCESSING NEEDED!")
    print("="*60)
    
    for audio_file in valid_files[:3]:  # Process first 3
        result = process_rf_direct(audio_file, api_key)
        if result:
            print("\n🔊 Playing comparison:")
            print("BEFORE (1 sec):")
            subprocess.run(["play", str(audio_file), "trim", "0", "1"], 
                         capture_output=True)
            print("AFTER (1 sec):")
            subprocess.run(["play", str(result), "trim", "0", "1"],
                         capture_output=True)
            print("-"*40)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Process specific file
        file_path = Path(sys.argv[1])
        if file_path.exists():
            process_rf_direct(file_path)
        else:
            print(f"File not found: {file_path}")
    else:
        main()