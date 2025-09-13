#!/usr/bin/env python3
"""
RF Digital Forensics Toolkit - ElevenLabs Audio Processing Module
Extreme noise suppression for SIGINT audio using ElevenLabs Isolation API
Location: Malta - Mediterranean Intelligence Hub
"""

import os
import asyncio
import aiohttp
import numpy as np
import soundfile as sf
from typing import Optional, Tuple, Dict, Any
from pathlib import Path
from datetime import datetime
import json
import hashlib
from enum import Enum

class ProcessingQuality(Enum):
    """Processing quality levels for cost optimization"""
    DRAFT = "draft"      # Quick processing, lower quality
    STANDARD = "standard" # Default quality
    HIGH = "high"        # Maximum quality for critical audio

class ElevenLabsProcessor:
    """
    ElevenLabs Audio Isolation API wrapper for RF signal audio processing.
    Handles extreme noise from RF captures including white noise, carrier bleed,
    intermodulation products, and atmospheric interference.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize ElevenLabs processor.
        
        Args:
            api_key: ElevenLabs API key (or set ELEVENLABS_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        if not self.api_key:
            raise ValueError("ElevenLabs API key required! Set ELEVENLABS_API_KEY env variable")
        
        self.base_url = "https://api.elevenlabs.io/v1"
        self.isolation_url = f"{self.base_url}/audio-isolation"
        
        # Cache directory for processed audio
        self.cache_dir = Path("cache/elevenlabs")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Statistics tracking
        self.stats = {
            "total_processed": 0,
            "total_bytes": 0,
            "cache_hits": 0,
            "api_calls": 0,
            "errors": 0
        }
    def _get_cache_key(self, audio_data: np.ndarray, quality: ProcessingQuality) -> str:
        """Generate cache key for audio data"""
        audio_hash = hashlib.sha256(audio_data.tobytes()).hexdigest()[:16]
        return f"{audio_hash}_{quality.value}"
    
    def _get_cached_result(self, cache_key: str) -> Optional[np.ndarray]:
        """Check if processed audio exists in cache"""
        cache_path = self.cache_dir / f"{cache_key}.wav"
        if cache_path.exists():
            self.stats["cache_hits"] += 1
            data, sr = sf.read(cache_path)
            return data
        return None
    
    def _save_to_cache(self, cache_key: str, audio_data: np.ndarray, sample_rate: int):
        """Save processed audio to cache"""
        cache_path = self.cache_dir / f"{cache_key}.wav"
        sf.write(cache_path, audio_data, sample_rate)
    
    async def process_audio(
        self,
        audio_path: str,
        quality: ProcessingQuality = ProcessingQuality.STANDARD,
        use_cache: bool = True
    ) -> Tuple[np.ndarray, int]:
        """
        Process audio file through ElevenLabs Isolation API.
        
        Args:
            audio_path: Path to input audio file
            quality: Processing quality level
            use_cache: Whether to use cached results
            
        Returns:
            Tuple of (processed_audio_array, sample_rate)
        """        # Load input audio
        audio_data, sample_rate = sf.read(audio_path)
        
        # Check cache if enabled
        if use_cache:
            cache_key = self._get_cache_key(audio_data, quality)
            cached = self._get_cached_result(cache_key)
            if cached is not None:
                print(f"✅ Cache hit for {Path(audio_path).name}")
                return cached, sample_rate
        
        # Process through API
        print(f"🔊 Processing {Path(audio_path).name} through ElevenLabs...")
        
        async with aiohttp.ClientSession() as session:
            headers = {
                "xi-api-key": self.api_key,
            }
            
            # Prepare multipart form data
            data = aiohttp.FormData()
            with open(audio_path, 'rb') as f:
                data.add_field('audio',
                             f,
                             filename=Path(audio_path).name,
                             content_type='audio/wav')
            
            # Add quality parameter if not standard
            if quality != ProcessingQuality.STANDARD:
                data.add_field('quality', quality.value)
            
            try:
                async with session.post(
                    self.isolation_url,                    headers=headers,
                    data=data
                ) as response:
                    if response.status == 200:
                        # Get processed audio
                        audio_bytes = await response.read()
                        
                        # Save to temporary file and load
                        temp_path = self.cache_dir / f"temp_{datetime.now().timestamp()}.wav"
                        with open(temp_path, 'wb') as f:
                            f.write(audio_bytes)
                        
                        processed_audio, sr = sf.read(temp_path)
                        temp_path.unlink()  # Clean up temp file
                        
                        # Update statistics
                        self.stats["api_calls"] += 1
                        self.stats["total_processed"] += 1
                        self.stats["total_bytes"] += len(audio_bytes)
                        
                        # Save to cache
                        if use_cache:
                            self._save_to_cache(cache_key, processed_audio, sr)
                        
                        print(f"✅ Successfully processed: {Path(audio_path).name}")
                        return processed_audio, sr
                    
                    else:
                        error_text = await response.text()
                        self.stats["errors"] += 1
                        raise Exception(f"API Error {response.status}: {error_text}")                        
            except Exception as e:
                self.stats["errors"] += 1
                print(f"❌ Error processing audio: {e}")
                raise

class RFNoisePreprocessor:
    """
    RF-specific noise preprocessing before sending to ElevenLabs.
    Handles RF-specific artifacts that standard denoisers don't understand.
    """
    
    def __init__(self, sample_rate: int = 48000):
        self.sample_rate = sample_rate
        
    def remove_carrier_artifacts(self, audio: np.ndarray) -> np.ndarray:
        """Remove carrier frequency bleed-through"""
        from scipy import signal
        
        # High-pass filter to remove DC offset and low-frequency carrier
        sos = signal.butter(4, 200, 'hp', fs=self.sample_rate, output='sos')
        return signal.sosfilt(sos, audio)
    
    def remove_power_line_noise(self, audio: np.ndarray) -> np.ndarray:
        """Remove 50/60Hz power line interference and harmonics"""
        from scipy import signal
        
        # Notch filters for power line frequencies
        freqs = [50, 60, 100, 120, 150, 180]  # Fundamentals and harmonics
        filtered = audio.copy()
        
        for freq in freqs:
            if freq < self.sample_rate / 2:  # Nyquist check
                b, a = signal.iirnotch(freq, 30, self.sample_rate)
                filtered = signal.filtfilt(b, a, filtered)
        
        return filtered    
    def remove_impulse_noise(self, audio: np.ndarray) -> np.ndarray:
        """Remove clicks and pops common in RF reception"""
        from scipy import signal
        
        # Median filter to remove impulse noise
        window_size = int(0.001 * self.sample_rate)  # 1ms window
        if window_size % 2 == 0:
            window_size += 1
        
        return signal.medfilt(audio, kernel_size=window_size)
    
    def spectral_gate(self, audio: np.ndarray, gate_db: float = -40) -> np.ndarray:
        """Apply spectral gating to reduce noise floor"""
        # FFT-based noise reduction
        fft = np.fft.rfft(audio)
        magnitude = np.abs(fft)
        phase = np.angle(fft)
        
        # Convert gate threshold to linear
        gate_linear = 10 ** (gate_db / 20)
        max_magnitude = np.max(magnitude)
        threshold = max_magnitude * gate_linear
        
        # Apply soft knee gating
        mask = np.where(magnitude > threshold, 1.0, magnitude / threshold)
        gated_fft = magnitude * mask * np.exp(1j * phase)
        
        return np.fft.irfft(gated_fft, len(audio))
    
    def preprocess(self, audio: np.ndarray) -> np.ndarray:
        """Apply full RF preprocessing pipeline"""
        print("🔧 Applying RF-specific preprocessing...")
        
        # Apply preprocessing stages
        audio = self.remove_carrier_artifacts(audio)
        audio = self.remove_power_line_noise(audio)
        audio = self.remove_impulse_noise(audio)
        audio = self.spectral_gate(audio)
        
        # Normalize audio
        max_val = np.max(np.abs(audio))
        if max_val > 0:
            audio = audio / max_val * 0.95
        
        return audio