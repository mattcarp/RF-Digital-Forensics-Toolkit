#!/usr/bin/env python3
"""
RF Audio Processing Pipeline with ElevenLabs Noise Suppression
For cleaning up noisy RF captures from HackRF/RTL-SDR
"""

import os
import asyncio
import numpy as np
from pathlib import Path
from typing import Optional, Tuple, List
import wave
import struct
from dataclasses import dataclass
import aiohttp
import aiofiles
from scipy import signal
from scipy.io import wavfile
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class AudioConfig:
    """Configuration for audio processing"""
    sample_rate: int = 48000
    chunk_size: int = 1024
    elevenlabs_api_key: Optional[str] = None
    quality: str = "standard"  # draft, standard, high
    
    def __post_init__(self):
        if not self.elevenlabs_api_key:
            self.elevenlabs_api_key = os.getenv("ELEVENLABS_API_KEY")

class RFAudioProcessor:
    """Multi-stage audio processing for RF captures"""
    
    def __init__(self, config: AudioConfig = None):
        self.config = config or AudioConfig()
        self.session = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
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
    
    async def process_with_elevenlabs(self, audio_path: Path, output_path: Path) -> bool:
        """Process audio through ElevenLabs Audio Isolation API"""
        
        if not self.config.elevenlabs_api_key:
            logger.warning("No ElevenLabs API key configured, skipping cloud processing")
            return False
            
        url = "https://api.elevenlabs.io/v1/audio-isolation"
        
        headers = {
            "xi-api-key": self.config.elevenlabs_api_key,
        }
        
        # Prepare multipart form data
        data = aiohttp.FormData()
        
        async with aiofiles.open(audio_path, 'rb') as f:
            file_content = await f.read()
            data.add_field('audio', file_content, 
                          filename=audio_path.name,
                          content_type='audio/wav')
        
        try:
            async with self.session.post(url, headers=headers, data=data) as response:
                if response.status == 200:
                    processed_audio = await response.read()
                    async with aiofiles.open(output_path, 'wb') as f:
                        await f.write(processed_audio)
                    logger.info(f"Successfully processed with ElevenLabs: {output_path}")
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"ElevenLabs API error {response.status}: {error_text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error processing with ElevenLabs: {e}")
            return False
    
    async def process_file(self, input_path: Path, output_dir: Path = None) -> Path:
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
        if self.config.elevenlabs_api_key:
            logger.info(f"Stage 3: ElevenLabs processing for {input_path.name}")
            success = await self.process_with_elevenlabs(temp_path, final_path)
            if not success:
                final_path = temp_path
        else:
            final_path = temp_path
            
        logger.info(f"Processing complete: {final_path}")
        return final_path
    
    async def batch_process(self, input_files: List[Path], output_dir: Path = None) -> List[Path]:
        """Process multiple audio files in batch"""
        
        results = []
        for input_file in input_files:
            try:
                result = await self.process_file(input_file, output_dir)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process {input_file}: {e}")
                
        return results

async def main():
    """Example usage with our captured RF audio"""
    
    # Set up processor
    config = AudioConfig(
        elevenlabs_api_key=os.getenv("ELEVENLABS_API_KEY"),
        quality="standard"
    )
    
    async with RFAudioProcessor(config) as processor:
        # Process marine VHF sample
        marine_file = Path("marine_ch16.wav")
        if marine_file.exists():
            logger.info("Processing marine VHF channel 16 audio...")
            result = await processor.process_file(marine_file)
            logger.info(f"Processed file saved to: {result}")
        
        # Find and process all voice captures in /tmp
        tmp_voices = list(Path("/private/tmp").glob("VOICE_*.wav"))
        if tmp_voices:
            logger.info(f"Found {len(tmp_voices)} voice captures to process")
            results = await processor.batch_process(tmp_voices[:5])  # Process first 5
            logger.info(f"Batch processing complete: {len(results)} files")

if __name__ == "__main__":
    asyncio.run(main())