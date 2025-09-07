#!/usr/bin/env python3
"""
ElevenLabs Audio Isolation Integration for RF Digital Forensics
Extreme noise suppression for RF-captured audio signals
Location: Malta - Mediterranean SIGINT Operations
"""

import os
import requests
import numpy as np
import wave
import tempfile
from pathlib import Path
from typing import Optional, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AudioQuality(Enum):
    """Quality presets based on signal importance"""
    DRAFT = "draft"      # Quick processing, lower quality
    STANDARD = "standard" # Balanced quality/speed
    HIGH = "high"        # Maximum quality for critical intercepts

@dataclass
class ProcessedAudio:
    """Container for processed audio results"""
    original_path: str
    processed_path: str
    quality: AudioQuality
    processing_time: float
    cost_estimate: float
    noise_reduction_db: Optional[float] = None
class ElevenLabsNoiseProcessor:
    """
    Advanced noise suppression for RF-captured audio using ElevenLabs API
    Optimized for maritime/aviation radio intercepts from Mediterranean region
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize with API key from env or parameter"""
        self.api_key = api_key or os.getenv('ELEVENLABS_API_KEY')
        if not self.api_key:
            raise ValueError("ElevenLabs API key required. Set ELEVENLABS_API_KEY env variable.")
        
        self.base_url = "https://api.elevenlabs.io/v1"
        self.headers = {"xi-api-key": self.api_key}
        
        # Cache directory for processed audio
        self.cache_dir = Path.home() / ".rf_forensics" / "audio_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Cost tracking
        self.session_cost = 0.0
        self.processed_count = 0
        
    def process_audio(self, 
                      audio_path: Union[str, Path], 
                      quality: AudioQuality = AudioQuality.STANDARD,
                      use_cache: bool = True) -> ProcessedAudio:
        """
        Process noisy RF audio through ElevenLabs isolation API
        
        Args:
            audio_path: Path to input audio file
            quality: Processing quality preset
            use_cache: Check cache before processing
        
        Returns:
            ProcessedAudio object with results
        """
        audio_path = Path(audio_path)        
        # Check cache first
        if use_cache:
            cached = self._check_cache(audio_path, quality)
            if cached:
                logger.info(f"Using cached result for {audio_path.name}")
                return cached
        
        start_time = time.time()
        
        # Call ElevenLabs API
        try:
            with open(audio_path, 'rb') as audio_file:
                files = {"audio": (audio_path.name, audio_file, "audio/wav")}
                
                # Audio Isolation endpoint
                response = requests.post(
                    f"{self.base_url}/audio-isolation",
                    headers=self.headers,
                    files=files,
                    timeout=60  # Longer timeout for large files
                )
                
                response.raise_for_status()
                
                # Save processed audio
                output_path = self._save_processed_audio(
                    response.content, 
                    audio_path, 
                    quality
                )
                
                processing_time = time.time() - start_time
                
                # Estimate cost (rough approximation)
                file_size_mb = audio_path.stat().st_size / (1024 * 1024)
                cost_estimate = file_size_mb * 0.01  # Adjust based on actual pricing                
                self.session_cost += cost_estimate
                self.processed_count += 1
                
                result = ProcessedAudio(
                    original_path=str(audio_path),
                    processed_path=str(output_path),
                    quality=quality,
                    processing_time=processing_time,
                    cost_estimate=cost_estimate
                )
                
                # Cache the result
                self._cache_result(result)
                
                logger.info(f"Processed {audio_path.name} in {processing_time:.2f}s")
                return result
                
        except requests.exceptions.RequestException as e:
            logger.error(f"API error: {e}")
            # Fallback to local processing if API fails
            return self._fallback_local_processing(audio_path, quality)
    
    def batch_process(self, 
                     audio_files: list[Union[str, Path]], 
                     quality: AudioQuality = AudioQuality.STANDARD,
                     max_workers: int = 3) -> list[ProcessedAudio]:
        """
        Process multiple audio files in parallel
        
        Args:
            audio_files: List of audio file paths
            quality: Processing quality for all files
            max_workers: Max parallel API calls
        """        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for audio_file in audio_files:
                future = executor.submit(self.process_audio, audio_file, quality)
                futures.append(future)
            
            results = []
            for future in futures:
                try:
                    result = future.result(timeout=120)
                    results.append(result)
                except Exception as e:
                    logger.error(f"Batch processing error: {e}")
                    
        return results
    
    def process_rf_capture(self, 
                          iq_data: np.ndarray, 
                          sample_rate: int,
                          frequency_mhz: float,
                          signal_type: str = "voice") -> ProcessedAudio:
        """
        Process raw IQ data from HackRF capture
        
        Args:
            iq_data: Complex IQ samples from RF capture
            sample_rate: Sample rate in Hz
            frequency_mhz: Center frequency in MHz
            signal_type: Type of signal (voice, data, mixed)
        """
        # RF-specific preprocessing
        audio = self._demodulate_and_filter(iq_data, sample_rate, signal_type)
        
        # Save to temp file for API processing
        temp_path = self._save_temp_audio(audio, sample_rate)        
        # Process through ElevenLabs
        result = self.process_audio(temp_path, AudioQuality.HIGH)
        
        # Add RF metadata
        result.frequency_mhz = frequency_mhz
        result.signal_type = signal_type
        
        return result
    
    def _demodulate_and_filter(self, 
                               iq_data: np.ndarray, 
                               sample_rate: int,
                               signal_type: str) -> np.ndarray:
        """Apply RF-specific preprocessing before noise suppression"""
        # Import signal processing libs
        from scipy import signal
        
        # AM demodulation for aviation
        if signal_type == "aviation":
            audio = np.abs(iq_data)  # Simple AM demod
            
        # FM demodulation for marine/FM broadcast
        elif signal_type in ["marine", "fm"]:
            phase = np.unwrap(np.angle(iq_data))
            audio = np.diff(phase)
            
        else:  # Default voice processing
            audio = np.real(iq_data)
        
        # Remove DC offset
        audio = audio - np.mean(audio)
        
        # Bandpass filter for voice (300-3400 Hz)        nyquist = sample_rate / 2
        low = 300 / nyquist
        high = 3400 / nyquist
        
        if high < 1.0:  # Only filter if within Nyquist
            b, a = signal.butter(4, [low, high], btype='band')
            audio = signal.filtfilt(b, a, audio)
        
        # Normalize
        audio = audio / np.max(np.abs(audio))
        
        return audio
    
    def _save_temp_audio(self, audio: np.ndarray, sample_rate: int) -> Path:
        """Save numpy array as WAV file for API processing"""
        temp_file = tempfile.NamedTemporaryFile(
            suffix='.wav', 
            delete=False,
            dir=self.cache_dir
        )
        
        # Convert to 16-bit PCM
        audio_int16 = (audio * 32767).astype(np.int16)
        
        with wave.open(temp_file.name, 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_int16.tobytes())
        
        return Path(temp_file.name)
        
    def _save_processed_audio(self, 
                             audio_data: bytes, 
                             original_path: Path,
                             quality: AudioQuality) -> Path:
        """Save processed audio with metadata"""
        # Create output filename with quality suffix
        output_name = f"{original_path.stem}_cleaned_{quality.value}{original_path.suffix}"
        output_path = self.cache_dir / output_name
        
        # Save audio data
        with open(output_path, 'wb') as f:
            f.write(audio_data)
        
        # Save metadata
        metadata = {
            "original": str(original_path),
            "processed": str(output_path),
            "quality": quality.value,
            "timestamp": time.time(),
            "api": "elevenlabs"
        }
        
        metadata_path = output_path.with_suffix('.json')
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        return output_path
    
    def _check_cache(self, audio_path: Path, quality: AudioQuality) -> Optional[ProcessedAudio]:
        """Check if processed version exists in cache"""
        # Generate cache key based on file hash and quality
        file_hash = self._get_file_hash(audio_path)        cache_name = f"{file_hash}_{quality.value}.wav"
        cache_path = self.cache_dir / cache_name
        
        if cache_path.exists():
            # Load metadata
            metadata_path = cache_path.with_suffix('.json')
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                
                return ProcessedAudio(
                    original_path=metadata['original'],
                    processed_path=str(cache_path),
                    quality=AudioQuality(metadata['quality']),
                    processing_time=0.0,  # Cached, no processing time
                    cost_estimate=0.0  # No cost for cached result
                )
        
        return None
    
    def _cache_result(self, result: ProcessedAudio):
        """Cache processed audio for future use"""
        # Create cache entry with file hash
        original_path = Path(result.original_path)
        file_hash = self._get_file_hash(original_path)
        
        cache_name = f"{file_hash}_{result.quality.value}.wav"
        cache_path = self.cache_dir / cache_name
        
        # Copy processed file to cache if not already there
        if not cache_path.exists():
            import shutil
            shutil.copy2(result.processed_path, cache_path)    
    def _get_file_hash(self, file_path: Path) -> str:
        """Generate hash of audio file for caching"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def _fallback_local_processing(self, audio_path: Path, quality: AudioQuality) -> ProcessedAudio:
        """Fallback to local noise suppression if API fails"""
        logger.warning("Falling back to local noise suppression")
        
        # Import local processing libs
        try:
            import noisereduce as nr
            import librosa
            
            # Load audio
            audio, sr = librosa.load(audio_path, sr=None)
            
            # Apply noise reduction
            reduced_noise = nr.reduce_noise(y=audio, sr=sr)
            
            # Save processed audio
            output_path = audio_path.with_stem(f"{audio_path.stem}_local_cleaned")
            
            import soundfile as sf
            sf.write(output_path, reduced_noise, sr)
            
            return ProcessedAudio(
                original_path=str(audio_path),
                processed_path=str(output_path),                quality=quality,
                processing_time=0.0,
                cost_estimate=0.0
            )
            
        except ImportError:
            logger.error("Local noise reduction libraries not installed")
            # Return original file if no fallback available
            return ProcessedAudio(
                original_path=str(audio_path),
                processed_path=str(audio_path),
                quality=quality,
                processing_time=0.0,
                cost_estimate=0.0
            )
    
    def get_session_stats(self) -> dict:
        """Get statistics for current session"""
        return {
            "processed_count": self.processed_count,
            "total_cost": round(self.session_cost, 2),
            "cache_size_mb": sum(
                f.stat().st_size for f in self.cache_dir.glob("*.wav")
            ) / (1024 * 1024),
            "cache_files": len(list(self.cache_dir.glob("*.wav")))
        }


# Integration with existing RF toolkit
class RFAudioPipeline:
    """Complete pipeline for RF audio processing"""
    
    def __init__(self, elevenlabs_api_key: Optional[str] = None):        self.noise_processor = ElevenLabsNoiseProcessor(elevenlabs_api_key)
        self.transcriber = None  # Will add OpenAI Whisper later
        
    def process_maritime_intercept(self, 
                                  audio_file: Union[str, Path],
                                  frequency_mhz: float = 156.8) -> dict:
        """
        Process maritime VHF intercept with full pipeline
        
        Args:
            audio_file: Path to captured audio
            frequency_mhz: Frequency (default Ch16)
        
        Returns:
            Dict with cleaned audio, transcript, and metadata
        """
        # Step 1: Noise suppression
        processed = self.noise_processor.process_audio(
            audio_file, 
            AudioQuality.HIGH
        )
        
        # Step 2: Transcription (placeholder for now)
        transcript = "TODO: Integrate OpenAI Whisper"
        
        # Step 3: Extract maritime-specific info
        metadata = {
            "frequency_mhz": frequency_mhz,
            "channel": self._get_marine_channel(frequency_mhz),
            "timestamp": time.time(),
            "location": "Malta",
            "processed_audio": processed.processed_path,
            "transcript": transcript
        }
        
        return metadata    
    def _get_marine_channel(self, freq_mhz: float) -> str:
        """Map frequency to marine VHF channel"""
        channels = {
            156.8: "Ch16 (Emergency)",
            156.3: "Ch06 (Intership)",
            156.65: "Ch13 (Navigation)",
            156.45: "Ch09 (Calling)",
            161.975: "AIS1",
            162.025: "AIS2"
        }
        return channels.get(freq_mhz, f"Unknown ({freq_mhz} MHz)")


if __name__ == "__main__":
    # Example usage
    print("RF Digital Forensics - ElevenLabs Integration")
    print("=" * 50)
    
    # Initialize processor
    processor = ElevenLabsNoiseProcessor()
    
    # Example: Process a noisy RF capture
    test_file = Path("captures/marine_vhf_ch16_noisy.wav")
    
    if test_file.exists():
        result = processor.process_audio(
            test_file,
            quality=AudioQuality.HIGH
        )
        
        print(f"✅ Processed: {result.original_path}")
        print(f"📁 Output: {result.processed_path}")
        print(f"⏱️ Time: {result.processing_time:.2f}s")
        print(f"💰 Cost: ${result.cost_estimate:.4f}")
    else:
        print("⚠️ No test file found. Set ELEVENLABS_API_KEY and add audio files to test.")
    
    # Show session stats
    stats = processor.get_session_stats()
    print(f"\n📊 Session Stats: {json.dumps(stats, indent=2)}")
