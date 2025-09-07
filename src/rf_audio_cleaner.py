#!/usr/bin/env python3
"""
RF Audio Cleaner - Local noise reduction for RF captures
Works with numpy/scipy only (no external dependencies)
"""

import numpy as np
from pathlib import Path
from scipy import signal
from scipy.io import wavfile
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RFAudioCleaner:
    """Clean up noisy RF audio captures"""
    
    @staticmethod
    def remove_rf_interference(audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Remove common RF interference patterns"""
        
        # Remove DC offset
        audio_data = audio_data - np.mean(audio_data)
        
        # Voice band filter (300-3400 Hz)
        sos = signal.butter(4, [300, 3400], 'bandpass', fs=sample_rate, output='sos')
        audio_data = signal.sosfilt(sos, audio_data)
        
        # Notch filters for Malta's 50Hz power line and harmonics
        for freq in [50, 100, 150, 200, 250]:
            b, a = signal.iirnotch(freq, 30, sample_rate)
            audio_data = signal.filtfilt(b, a, audio_data)
        
        return audio_data
    
    @staticmethod
    def adaptive_noise_gate(audio_data: np.ndarray, threshold_percentile: int = 20) -> np.ndarray:
        """Simple noise gate based on signal amplitude"""
        
        # Calculate dynamic threshold
        threshold = np.percentile(np.abs(audio_data), threshold_percentile)
        
        # Apply gate
        mask = np.abs(audio_data) > threshold
        audio_data = audio_data * mask
        
        return audio_data
    
    @staticmethod  
    def enhance_voice(audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Enhance voice frequencies"""
        
        # Emphasis on speech formants (700-3000 Hz)
        sos = signal.butter(2, [700, 3000], 'bandpass', fs=sample_rate, output='sos')
        enhanced = signal.sosfilt(sos, audio_data)
        
        # Mix with original (50/50)
        audio_data = 0.5 * audio_data + 0.5 * enhanced
        
        # Normalize
        max_val = np.max(np.abs(audio_data))
        if max_val > 0:
            audio_data = audio_data / max_val * 0.9
            
        return audio_data
    
    def clean_audio(self, input_path: Path, output_dir: Path = None) -> Path:
        """Main cleaning pipeline"""
        
        if output_dir is None:
            output_dir = input_path.parent / "cleaned"
        output_dir.mkdir(exist_ok=True)
        
        # Read audio
        logger.info(f"Processing: {input_path.name}")
        sample_rate, audio_data = wavfile.read(input_path)
        
        # Convert to mono if needed
        if len(audio_data.shape) > 1:
            audio_data = np.mean(audio_data, axis=1)
            
        # Convert to float
        if audio_data.dtype == np.int16:
            audio_data = audio_data.astype(np.float32) / 32768.0
        
        # Apply cleaning stages
        logger.info("  → Removing RF interference...")
        audio_data = self.remove_rf_interference(audio_data, sample_rate)
        
        logger.info("  → Applying noise gate...")
        audio_data = self.adaptive_noise_gate(audio_data)
        
        logger.info("  → Enhancing voice frequencies...")
        audio_data = self.enhance_voice(audio_data, sample_rate)
        
        # Save result
        output_path = output_dir / f"{input_path.stem}_cleaned.wav"
        wavfile.write(output_path, sample_rate, (audio_data * 32767).astype(np.int16))
        
        logger.info(f"  ✓ Saved to: {output_path}")
        return output_path

def main():
    """Process our RF audio samples"""
    
    cleaner = RFAudioCleaner()
    
    # Process marine VHF
    marine_file = Path("marine_ch16.wav")
    if marine_file.exists():
        logger.info("\n=== Marine VHF Channel 16 ===")
        cleaner.clean_audio(marine_file)
    
    # Process aviation samples
    aviation_files = list(Path("/private/tmp").glob("VOICE_121.5MHz*.wav"))
    if aviation_files:
        logger.info(f"\n=== Aviation Emergency Frequency (121.5 MHz) ===")
        for f in aviation_files[:2]:  # Process first 2
            cleaner.clean_audio(f)
    
    # Process marine samples
    marine_files = list(Path("/private/tmp").glob("VOICE_156*.wav")) + \
                   list(Path("/private/tmp").glob("VOICE_162*.wav"))
    if marine_files:
        logger.info(f"\n=== Marine VHF Samples ===")
        for f in marine_files[:2]:  # Process first 2
            cleaner.clean_audio(f)
    
    logger.info("\n✅ Audio cleaning complete!")

if __name__ == "__main__":
    main()