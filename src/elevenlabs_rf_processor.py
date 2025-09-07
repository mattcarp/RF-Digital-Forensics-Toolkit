#!/usr/bin/env python3
"""
ElevenLabs Audio Isolation for RF Captures
Extreme noise reduction for radio communications
"""

import os
import subprocess
import json
from pathlib import Path
from scipy.io import wavfile
import numpy as np
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ElevenLabsRFProcessor:
    """Process RF audio through ElevenLabs Audio Isolation API"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        if not self.api_key:
            raise ValueError("ElevenLabs API key required. Set ELEVENLABS_API_KEY env var.")
    
    def process_audio(self, input_path: Path, output_dir: Path = None) -> Path:
        """Send audio to ElevenLabs for noise removal"""
        
        if output_dir is None:
            output_dir = input_path.parent / "elevenlabs_cleaned"
        output_dir.mkdir(exist_ok=True)
        
        output_path = output_dir / f"{input_path.stem}_elevenlabs.wav"
        
        logger.info(f"Processing {input_path.name} with ElevenLabs...")
        
        # Use curl for the API call (avoiding dependency issues)
        cmd = [
            "curl", "-X", "POST",
            "https://api.elevenlabs.io/v1/audio-isolation",
            "-H", f"xi-api-key: {self.api_key}",
            "-F", f"audio=@{input_path}",
            "-F", "file_format=other",
            "-o", str(output_path),
            "-s", "-w", "%{http_code}"
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
            status_code = result.stdout.strip()
            
            if status_code == "200":
                logger.info(f"  ✓ Success! Saved to: {output_path}")
                return output_path
            else:
                logger.error(f"  ✗ API returned status {status_code}")
                if output_path.exists():
                    # Read error response
                    with open(output_path, 'r') as f:
                        error = f.read()
                        logger.error(f"  Error: {error}")
                    output_path.unlink()  # Remove error file
                return None
                
        except Exception as e:
            logger.error(f"  ✗ Failed: {e}")
            return None
    
    def batch_process(self, pattern: str = None) -> list:
        """Process multiple RF audio files"""
        
        results = []
        
        # Default patterns for our RF captures
        if pattern:
            files = list(Path("/private/tmp").glob(pattern))
        else:
            # Process different frequency bands
            patterns = [
                "VOICE_121.5MHz*.wav",  # Aviation emergency
                "VOICE_156*.wav",       # Marine VHF
                "VOICE_162*.wav",       # Marine AIS region
                "VOICE_446*.wav",       # PMR446 walkie-talkies
            ]
            files = []
            for p in patterns:
                files.extend(list(Path("/private/tmp").glob(p)))
        
        # Also check local marine file
        local_marine = Path("marine_ch16.wav")
        if local_marine.exists():
            files.insert(0, local_marine)
        
        # Process cleaned versions if they exist
        cleaned_files = list(Path("/private/tmp/cleaned").glob("*.wav"))
        if cleaned_files:
            files.extend(cleaned_files[:3])  # Add first 3 cleaned files
        
        if not files:
            logger.warning("No audio files found to process")
            return results
        
        logger.info(f"\n{'='*50}")
        logger.info(f"Processing {len(files)} RF audio samples with ElevenLabs")
        logger.info(f"{'='*50}\n")
        
        for i, file in enumerate(files[:5], 1):  # Limit to 5 for demo
            logger.info(f"[{i}/{min(len(files), 5)}] {file.name}")
            result = self.process_audio(file)
            if result:
                results.append(result)
                
                # Show file sizes for comparison
                original_size = file.stat().st_size
                processed_size = result.stat().st_size
                logger.info(f"  Size: {original_size:,} → {processed_size:,} bytes")
        
        logger.info(f"\n✅ Processed {len(results)} files successfully!")
        return results
    
    def compare_audio_quality(self, original: Path, processed: Path):
        """Compare original vs processed audio metrics"""
        
        # Load audio files
        sr1, data1 = wavfile.read(original)
        sr2, data2 = wavfile.read(processed)
        
        # Convert to float
        if data1.dtype == np.int16:
            data1 = data1.astype(np.float32) / 32768.0
        if data2.dtype == np.int16:
            data2 = data2.astype(np.float32) / 32768.0
        
        # Calculate SNR improvement
        noise_floor_original = np.std(data1[np.abs(data1) < np.percentile(np.abs(data1), 10)])
        noise_floor_processed = np.std(data2[np.abs(data2) < np.percentile(np.abs(data2), 10)])
        
        if noise_floor_original > 0:
            noise_reduction_db = 20 * np.log10(noise_floor_original / max(noise_floor_processed, 1e-10))
            logger.info(f"\n📊 Noise Reduction: {noise_reduction_db:.1f} dB")
        
        # Dynamic range
        dr_original = 20 * np.log10(np.max(np.abs(data1)) / max(noise_floor_original, 1e-10))
        dr_processed = 20 * np.log10(np.max(np.abs(data2)) / max(noise_floor_processed, 1e-10))
        logger.info(f"📈 Dynamic Range: {dr_original:.1f} → {dr_processed:.1f} dB")

def main():
    """Demo ElevenLabs processing on RF captures"""
    
    # Check for API key
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        logger.error("\n⚠️  Please set your ElevenLabs API key:")
        logger.error("    export ELEVENLABS_API_KEY='your_key_here'")
        logger.error("\nYou mentioned you have a developer account - please provide the key!")
        return
    
    processor = ElevenLabsRFProcessor(api_key)
    
    # Process RF samples
    results = processor.batch_process()
    
    # Compare quality if we have results
    if results and Path("marine_ch16.wav").exists():
        logger.info("\n=== Audio Quality Comparison ===")
        processor.compare_audio_quality(
            Path("marine_ch16.wav"),
            results[0]
        )

if __name__ == "__main__":
    main()