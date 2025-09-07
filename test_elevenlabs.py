#!/usr/bin/env python3
"""
Test ElevenLabs integration with HackRF captures
Demonstrates the complete RF audio processing pipeline
"""

import os
import sys
import numpy as np
from pathlib import Path

# Add project to path
sys.path.append(str(Path(__file__).parent))

from elevenlabs_integration import ElevenLabsNoiseProcessor, RFAudioPipeline, AudioQuality

def test_elevenlabs_with_rf_capture():
    """Test the ElevenLabs integration with actual RF captures"""
    
    print("🎯 RF Digital Forensics - ElevenLabs Noise Suppression Test")
    print("=" * 60)
    
    # Check for API key
    if not os.getenv('ELEVENLABS_API_KEY'):
        print("⚠️  Please set ELEVENLABS_API_KEY environment variable")
        print("   export ELEVENLABS_API_KEY='your_key_here'")
        return
    
    # Initialize pipeline
    pipeline = RFAudioPipeline()
    
    # Look for captured audio files
    captures_dir = Path("captures")
    if not captures_dir.exists():
        captures_dir.mkdir()
        print(f"📁 Created captures directory: {captures_dir}")
    
    audio_files = list(captures_dir.glob("*.wav"))
    
    if not audio_files:
        print("\n⚠️  No audio files found in captures/")
        print("   Place your HackRF captured audio files there")
        print("\n📡 Example capture commands:")
        print("   # Marine VHF Ch16:")
        print("   hackrf_transfer -r ch16.iq -f 156800000 -s 2000000 -n 10000000")
        print("   # FM broadcast:")
        print("   hackrf_transfer -r fm103.iq -f 103700000 -s 2000000 -n 20000000")
        return
    
    print(f"\n📂 Found {len(audio_files)} audio files to process")
    
    # Process each file
    for audio_file in audio_files:
        print(f"\n🔊 Processing: {audio_file.name}")
        print("-" * 40)
        
        try:
            # Determine signal type from filename
            if "marine" in audio_file.name.lower() or "vhf" in audio_file.name.lower():
                signal_type = "marine"
                freq = 156.8  # Ch16 default
            elif "aviation" in audio_file.name.lower():
                signal_type = "aviation" 
                freq = 121.5  # Emergency freq
            else:
                signal_type = "voice"
                freq = 103.7  # FM default
            
            # Process with different quality levels
            for quality in [AudioQuality.DRAFT, AudioQuality.HIGH]:
                print(f"\n  Testing {quality.value} quality...")
                
                result = pipeline.noise_processor.process_audio(
                    audio_file,
                    quality=quality,
                    use_cache=True
                )
                
                print(f"  ✅ Cleaned audio: {Path(result.processed_path).name}")
                print(f"  ⏱️  Processing time: {result.processing_time:.2f}s")
                print(f"  💰 Estimated cost: ${result.cost_estimate:.4f}")
                
                # Only test draft for subsequent files to save API calls
                if quality == AudioQuality.DRAFT:
                    break
                    
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    # Show session statistics
    stats = pipeline.noise_processor.get_session_stats()
    print("\n" + "=" * 60)
    print("📊 Session Statistics:")
    print(f"  Files processed: {stats['processed_count']}")
    print(f"  Total cost: ${stats['total_cost']:.2f}")
    print(f"  Cache size: {stats['cache_size_mb']:.1f} MB")
    print(f"  Cached files: {stats['cache_files']}")
    
    print("\n✨ Next steps:")
    print("  1. Add OpenAI Whisper for transcription")
    print("  2. Integrate with real-time HackRF capture")
    print("  3. Add speech-to-speech with OpenAI Realtime API")
    print("  4. Build Mediterranean maritime intelligence dashboard")

if __name__ == "__main__":
    test_elevenlabs_with_rf_capture()
