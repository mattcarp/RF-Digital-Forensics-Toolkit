#!/usr/bin/env python3
"""
Process Malta FM audio with ElevenLabs
Combines local RF cleaning + ElevenLabs AI noise removal
"""

import os
import sys
import subprocess
from pathlib import Path
from scipy.io import wavfile
import numpy as np
from scipy import signal

def preprocess_for_elevenlabs(input_path: Path, output_path: Path):
    """Prepare audio for ElevenLabs processing"""
    
    # Read audio
    sample_rate, audio_data = wavfile.read(input_path)
    
    # Convert to mono if stereo
    if len(audio_data.shape) > 1:
        audio_data = np.mean(audio_data, axis=1)
    
    # Convert to float
    if audio_data.dtype == np.int16:
        audio_data = audio_data.astype(np.float32) / 32768.0
    
    # Remove DC offset (critical for RF audio)
    audio_data = audio_data - np.mean(audio_data)
    
    # Bandpass filter for voice (300-3400 Hz)
    sos = signal.butter(4, [300, 3400], 'bandpass', fs=sample_rate, output='sos')
    audio_data = signal.sosfilt(sos, audio_data)
    
    # Remove 50Hz + harmonics (Malta power grid)
    for freq in [50, 100, 150, 200]:
        b, a = signal.iirnotch(freq, 30, sample_rate)
        audio_data = signal.filtfilt(b, a, audio_data)
    
    # Normalize
    max_val = np.max(np.abs(audio_data))
    if max_val > 0:
        audio_data = audio_data / max_val * 0.9
    
    # Save preprocessed audio
    wavfile.write(output_path, sample_rate, (audio_data * 32767).astype(np.int16))
    print(f"✓ Preprocessed: {output_path}")
    return output_path

def send_to_elevenlabs(input_path: Path, output_path: Path, api_key: str):
    """Send to ElevenLabs Audio Isolation API"""
    
    print(f"→ Sending to ElevenLabs API...")
    
    cmd = [
        "curl", "-X", "POST",
        "https://api.elevenlabs.io/v1/audio-isolation",
        "-H", f"xi-api-key: {api_key}",
        "-F", f"audio=@{input_path}",
        "-F", "file_format=other",
        "-o", str(output_path),
        "-s", "-w", "HTTP Status: %{http_code}\\n"
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stdout)
    
    if "HTTP Status: 200" in result.stdout and output_path.exists():
        print(f"✓ ElevenLabs processed: {output_path}")
        return True
    else:
        print(f"✗ Failed. Check API key and try again.")
        if output_path.exists():
            with open(output_path, 'r') as f:
                print(f"Error: {f.read()}")
        return False

def main():
    # Get API key
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        print("\n⚠️  Please set your ElevenLabs API key:")
        print("    export ELEVENLABS_API_KEY='your_key_here'")
        sys.exit(1)
    
    # Process Malta FM captures
    files = [
        Path("/private/tmp/fm_capture.wav"),
        Path("/private/tmp/malta_fm.wav"),
    ]
    
    output_dir = Path("/private/tmp/elevenlabs_processed")
    output_dir.mkdir(exist_ok=True)
    
    for input_file in files:
        if not input_file.exists():
            continue
            
        print(f"\n{'='*50}")
        print(f"Processing: {input_file.name}")
        print(f"{'='*50}")
        
        # Step 1: Preprocess
        preprocessed = output_dir / f"{input_file.stem}_preprocessed.wav"
        preprocess_for_elevenlabs(input_file, preprocessed)
        
        # Step 2: Send to ElevenLabs
        final = output_dir / f"{input_file.stem}_final.wav"
        if send_to_elevenlabs(preprocessed, final, api_key):
            
            # Step 3: Play comparison
            print("\n🔊 Playing comparison...")
            print("Original (3 sec):")
            subprocess.run(["play", str(input_file), "trim", "0", "3"])
            
            print("\nElevenLabs cleaned (3 sec):")
            subprocess.run(["play", str(final), "trim", "0", "3"])

if __name__ == "__main__":
    main()