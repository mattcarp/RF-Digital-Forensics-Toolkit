#!/usr/bin/env python3
"""
Simple RF Audio Processing Pipeline 
For cleaning up noisy RF captures from HackRF/RTL-SDR
"""

import os
import numpy as np
from pathlib import Path
from scipy import signal
from scipy.io import wavfile
import logging
import requests

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleRFAudioProcessor:
    """Simple synchronous audio processor for RF captures"""
    
    def __init__(self, elevenlabs_api_key=None):
        self.api_key = elevenlabs_api_key or os.getenv("ELEVENLABS_API_KEY")
        
    def preprocess_rf_audio(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """RF-specific preprocessing to remove common interference"""
        
        # Remove DC offset (common in direct conversion receivers)
        audio_data = audio_data - np.mean(audio_data)
        
        # High-pass filter to remove sub-audio frequencies and power line hum
        sos = signal.butter(4, 80, 'hp', fs=sample_rate, output='sos')
        audio_data = signal.sosfilt(sos, audio_data)
        
        # Low-pass filter to remove anything above voice band
        sos = signal.butter(4, 3400, 'lp', fs=sample_rate, output='sos')
        audio_data = signal.sosfilt(sos, audio_data)
        
        # Notch filter for 50Hz European power line interference (Malta)
        f0 = 50.0  # Frequency to remove
        Q = 30.0   # Quality factor
        b, a = signal.iirnotch(f0, Q, sample_rate)
        audio_data = signal.filtfilt(b, a, audio_data)
        
        # Remove harmonics of 50Hz up to 250Hz
        for harmonic in [100, 150, 200, 250]:
            b, a = signal.iirnotch(harmonic, Q, sample_rate)
            audio_data = signal.filtfilt(b, a, audio_data)
        
        # Normalize amplitude
        max_val = np.max(np.abs(audio_data))
        if max_val > 0:
            audio_data = audio_data / max_val * 0.8
            
        return audio_data
    
    def spectral_gate(self, audio_data: np.ndarray, sample_rate: int, 
                     noise_floor_db: float = -40) -> np.ndarray:
        """Apply spectral gating to remove background noise"""
        
        # STFT parameters
        nperseg = 256
        noverlap = 128
        
        # Compute STFT
        f, t, Zxx = signal.stft(audio_data, sample_rate, nperseg=nperseg, noverlap=noverlap)
        
        # Convert to magnitude and phase
        magnitude = np.abs(Zxx)
        phase = np.angle(Zxx)
        
        # Convert to dB
        magnitude_db = 20 * np.log10(magnitude + 1e-10)
        
        # Create gate mask
        gate_mask = magnitude_db > noise_floor_db
        
        # Apply gate
        magnitude_gated = magnitude * gate_mask
        
        # Reconstruct complex STFT
        Zxx_gated = magnitude_gated * np.exp(1j * phase)
        
        # Inverse STFT
        _, audio_gated = signal.istft(Zxx_gated, sample_rate, nperseg=nperseg, noverlap=noverlap)
        
        return audio_gated
    
    def process_with_elevenlabs(self, audio_path: Path, output_path: Path) -> bool:
        """Process audio through ElevenLabs Audio Isolation API"""
        
        if not self.api_key:
            logger.warning("No ElevenLabs API key configured, skipping cloud processing")
            return False
            
        url = "https://api.elevenlabs.io/v1/audio-isolation"
        
        headers = {
            "xi-api-key": self.api_key,
        }
        
        try:
            with open(audio_path, 'rb') as f:
                files = {'audio': (audio_path.name, f, 'audio/wav')}
                response = requests.post(url, headers=headers, files=files)
                
            if response.status_code == 200:
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                logger.info(f"Successfully processed with ElevenLabs: {output_path}")
                return True
            else:
                logger.error(f"ElevenLabs API error {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error processing with ElevenLabs: {e}")
            return False
    
    def process_file(self, input_path: Path, output_dir: Path = None) -> Path:
        """Process a single audio file through the full pipeline"""
        
        if output_dir is None:
            output_dir = input_path.parent / "processed"
        output_dir.mkdir(exist_ok=True)
        
        # Read input audio
        sample_rate, audio_data = wavfile.read(input_path)
        
        # Ensure mono
        if len(audio_data.shape) > 1:
            audio_data = np.mean(audio_data, axis=1)
        
        # Convert to float
        if audio_data.dtype == np.int16:
            audio_data = audio_data.astype(np.float32) / 32768.0
        elif audio_data.dtype == np.int32:
            audio_data = audio_data.astype(np.float32) / 2147483648.0
            
        # Stage 1: RF preprocessing
        logger.info(f"Stage 1: RF preprocessing for {input_path.name}")
        audio_data = self.preprocess_rf_audio(audio_data, sample_rate)
        
        # Stage 2: Spectral gating
        logger.info(f"Stage 2: Spectral gating for {input_path.name}")
        audio_data = self.spectral_gate(audio_data, sample_rate)
        
        # Save intermediate result
        temp_path = output_dir / f"{input_path.stem}_local_processed.wav"
        wavfile.write(temp_path, sample_rate, (audio_data * 32767).astype(np.int16))
        
        # Stage 3: ElevenLabs processing (if available)
        final_path = output_dir / f"{input_path.stem}_final.wav"
        if self.api_key:
            logger.info(f"Stage 3: ElevenLabs processing for {input_path.name}")
            success = self.process_with_elevenlabs(temp_path, final_path)
            if not success:
                final_path = temp_path
        else:
            final_path = temp_path
            logger.info("No API key, using local processing only")
            
        logger.info(f"Processing complete: {final_path}")
        return final_path

def main():
    """Example usage with our captured RF audio"""
    
    # Set up processor
    processor = SimpleRFAudioProcessor()
    
    # Process marine VHF sample
    marine_file = Path("marine_ch16.wav")
    if marine_file.exists():
        logger.info("Processing marine VHF channel 16 audio...")
        result = processor.process_file(marine_file)
        logger.info(f"Processed file saved to: {result}")
    else:
        logger.info("Marine file not found, trying temp files...")
        
    # Find and process voice captures in /tmp
    tmp_voices = list(Path("/private/tmp").glob("VOICE_*.wav"))
    if tmp_voices:
        logger.info(f"Found {len(tmp_voices)} voice captures")
        # Process first one as demo
        result = processor.process_file(tmp_voices[0])
        logger.info(f"Processed: {result}")
    else:
        logger.info("No voice captures found in /tmp")

if __name__ == "__main__":
    main()