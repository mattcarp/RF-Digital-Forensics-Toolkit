#!/usr/bin/env python3
"""
Enhanced Real-Time Audio Processing Pipeline for Kenneth
Builds on the ElevenLabs breakthrough for RF signal intelligence
Location: Malta Mediterranean Intelligence Hub
"""

import asyncio
import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import AsyncGenerator, Dict, List, Optional, Tuple

import numpy as np
import requests
import soundfile as sf

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("KennethAudioPipeline")


@dataclass
class AudioSegment:
    """Audio segment for processing"""

    data: np.ndarray
    sample_rate: int
    timestamp: datetime
    frequency: float
    signal_strength: float
    metadata: Dict = None


@dataclass
class ProcessingResult:
    """Result from audio processing pipeline"""

    original_audio: AudioSegment
    cleaned_audio: Optional[np.ndarray] = None
    transcription: Optional[str] = None
    language: Optional[str] = None
    confidence: float = 0.0
    threat_level: str = "UNKNOWN"
    keywords_detected: List[str] = None
    processing_time_ms: float = 0.0
    elevenlabs_used: bool = False


class ElevenLabsProcessor:
    """ElevenLabs Audio Isolation for extreme noise suppression"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.elevenlabs.io/v1"
        self.session = requests.Session()
        self.session.headers.update(
            {"xi-api-key": api_key, "Content-Type": "audio/wav"}
        )

        # Cost optimization with local cache
        self.cache_dir = Path("audio_cache")
        self.cache_dir.mkdir(exist_ok=True)
        self.cache_hit_count = 0
        self.api_call_count = 0

        logger.info("🎵 ElevenLabs Audio Isolation initialized")

    def _get_cache_key(self, audio_data: np.ndarray) -> str:
        """Generate cache key for audio data"""
        return f"audio_{hash(audio_data.tobytes())}.wav"

    async def isolate_speech(
        self,
        audio_data: np.ndarray,
        sample_rate: int,
        quality: str = "standard",  # draft, standard, high
    ) -> Tuple[np.ndarray, bool]:
        """
        Isolate speech from noisy RF audio using ElevenLabs
        Returns: (cleaned_audio, cache_hit)
        """
        start_time = time.time()

        # Check cache first
        cache_key = self._get_cache_key(audio_data)
        cache_path = self.cache_dir / cache_key

        if cache_path.exists():
            self.cache_hit_count += 1
            cleaned_audio, _ = sf.read(cache_path)
            logger.info(f"🎯 Cache hit! {self.cache_hit_count} total cache hits")
            return cleaned_audio, True

        # Prepare audio for API
        temp_input = self.cache_dir / f"temp_input_{int(time.time())}.wav"
        sf.write(temp_input, audio_data, sample_rate)

        try:
            # Call ElevenLabs Audio Isolation API
            with open(temp_input, "rb") as audio_file:
                response = self.session.post(
                    f"{self.base_url}/audio-isolation",
                    files={"audio": audio_file},
                    data={"quality": quality},
                )

            if response.status_code == 200:
                self.api_call_count += 1

                # Save to cache
                with open(cache_path, "wb") as f:
                    f.write(response.content)

                # Load cleaned audio
                cleaned_audio, _ = sf.read(cache_path)

                processing_time = (time.time() - start_time) * 1000
                logger.info(
                    f"✨ ElevenLabs isolation complete: {processing_time:.1f}ms"
                )
                logger.info(
                    f"📊 API calls: {self.api_call_count}, Cache hits: {self.cache_hit_count}"
                )

                return cleaned_audio, False

            else:
                logger.error(f"❌ ElevenLabs API error: {response.status_code}")
                return audio_data, False  # Return original on failure

        except Exception as e:
            logger.error(f"💥 ElevenLabs processing failed: {e}")
            return audio_data, False

        finally:
            # Cleanup temp file
            if temp_input.exists():
                temp_input.unlink()


class LocalNoiseSuppressionProcessor:
    """Local noise suppression for real-time low-latency processing"""

    def __init__(self):
        self.enabled = True
        logger.info("🔇 Local noise suppression initialized")

    def apply_spectral_gating(
        self, audio_data: np.ndarray, sample_rate: int, gate_threshold_db: float = -20.0
    ) -> np.ndarray:
        """Apply spectral gating for noise reduction"""
        try:
            # Simple spectral gating implementation
            # In production, would use more sophisticated algorithms

            # Convert to frequency domain
            fft = np.fft.rfft(audio_data)
            magnitude = np.abs(fft)
            phase = np.angle(fft)

            # Calculate noise floor
            noise_floor = np.percentile(magnitude, 10)
            gate_threshold = noise_floor * (10 ** (gate_threshold_db / 20))

            # Apply gating
            gated_magnitude = np.where(
                magnitude > gate_threshold,
                magnitude,
                magnitude * 0.1,  # Reduce noise by 90%
            )

            # Reconstruct audio
            gated_fft = gated_magnitude * np.exp(1j * phase)
            cleaned_audio = np.fft.irfft(gated_fft, len(audio_data))

            return cleaned_audio.astype(np.float32)

        except Exception as e:
            logger.error(f"Spectral gating failed: {e}")
            return audio_data


class VoiceActivityDetector:
    """Voice Activity Detection for RF communications"""

    def __init__(self):
        self.enabled = True
        self.energy_threshold = 0.01
        self.zero_crossing_threshold = 0.1
        logger.info("🗣️ Voice Activity Detector initialized")

    def detect_voice_activity(
        self, audio_data: np.ndarray, sample_rate: int, frame_size_ms: int = 20
    ) -> List[Tuple[float, float]]:
        """
        Detect voice activity segments
        Returns list of (start_time, end_time) tuples in seconds
        """
        frame_size = int(sample_rate * frame_size_ms / 1000)
        hop_size = frame_size // 2

        voice_segments = []
        current_segment_start = None

        for i in range(0, len(audio_data) - frame_size, hop_size):
            frame = audio_data[i : i + frame_size]

            # Energy-based detection
            energy = np.sum(frame**2) / len(frame)

            # Zero crossing rate
            zero_crossings = np.sum(np.diff(np.sign(frame)) != 0) / len(frame)

            # Voice activity decision
            is_voice = (
                energy > self.energy_threshold
                and zero_crossings > self.zero_crossing_threshold
            )

            time_pos = i / sample_rate

            if is_voice and current_segment_start is None:
                current_segment_start = time_pos
            elif not is_voice and current_segment_start is not None:
                voice_segments.append((current_segment_start, time_pos))
                current_segment_start = None

        # Handle segment that extends to end of audio
        if current_segment_start is not None:
            voice_segments.append(
                (current_segment_start, len(audio_data) / sample_rate)
            )

        return voice_segments


class ThreatKeywordDetector:
    """Keyword detection for threat assessment"""

    def __init__(self):
        # Mediterranean threat keywords in multiple languages
        self.threat_keywords = {
            "english": [
                "bomb",
                "attack",
                "weapon",
                "kill",
                "destroy",
                "explosive",
                "smuggle",
                "drugs",
                "illegal",
                "ransom",
                "kidnap",
                "terror",
                "mayday",
                "emergency",
                "distress",
                "sinking",
                "fire",
                "help",
            ],
            "maltese": [
                "bomba",
                "attakk",
                "arma",
                "oqtol",
                "nesfx",
                "splodenti",
                "tahrib",
                "drogi",
                "illegali",
                "fdija",
                "kidnappar",
                "terrur",
                "ajjut",
                "emerġenza",
                "nċident",
                "għaraq",
                "nar",
            ],
            "arabic": [
                "قنبلة",
                "هجوم",
                "سلاح",
                "اقتل",
                "دمر",
                "متفجرات",
                "تهريب",
                "مخدرات",
                "غير قانوني",
                "فدية",
                "اختطاف",
                "إرهاب",
                "نجدة",
                "طوارئ",
                "محنة",
                "غرق",
                "حريق",
                "مساعدة",
            ],
            "italian": [
                "bomba",
                "attacco",
                "arma",
                "uccidere",
                "distruggere",
                "esplosivo",
                "contrabbando",
                "droga",
                "illegale",
                "riscatto",
                "rapire",
                "terrore",
                "mayday",
                "emergenza",
                "pericolo",
                "affondare",
                "fuoco",
                "aiuto",
            ],
        }

        self.distress_keywords = {
            "english": [
                "help",
                "emergency",
                "mayday",
                "pan pan",
                "sos",
                "distress",
                "sinking",
                "fire",
                "medical",
                "injured",
                "lost",
                "stranded",
            ],
            "maltese": [
                "ajjut",
                "emerġenza",
                "periklu",
                "għaraq",
                "nar",
                "mediċi",
                "mkisser",
                "mitluf",
                "mehbusa",
            ],
        }

        logger.info("🚨 Threat keyword detector initialized")

    def analyze_transcript(self, text: str) -> Dict:
        """Analyze transcript for threat keywords"""
        text_lower = text.lower()
        detected_keywords = []
        threat_level = "LOW"
        language_detected = "unknown"

        # Check each language
        for lang, keywords in self.threat_keywords.items():
            found_in_lang = []
            for keyword in keywords:
                if keyword in text_lower:
                    found_in_lang.append(keyword)
                    detected_keywords.append(f"{keyword}({lang})")

            if found_in_lang:
                language_detected = lang
                if len(found_in_lang) >= 3:
                    threat_level = "CRITICAL"
                elif len(found_in_lang) >= 2:
                    threat_level = "HIGH"
                elif len(found_in_lang) >= 1:
                    threat_level = "MEDIUM"

        # Check for distress signals
        distress_detected = []
        for lang, keywords in self.distress_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    distress_detected.append(f"{keyword}({lang})")

        return {
            "threat_keywords": detected_keywords,
            "distress_keywords": distress_detected,
            "threat_level": threat_level,
            "language_detected": language_detected,
            "confidence": len(detected_keywords) / 10.0,  # Simple confidence
        }


class EnhancedAudioPipeline:
    """Enhanced real-time audio processing pipeline for Kenneth"""

    def __init__(self, elevenlabs_api_key: str):
        self.elevenlabs = ElevenLabsProcessor(elevenlabs_api_key)
        self.local_processor = LocalNoiseSuppressionProcessor()
        self.vad = VoiceActivityDetector()
        self.threat_detector = ThreatKeywordDetector()

        # Processing queues
        self.input_queue = asyncio.Queue(maxsize=100)
        self.output_queue = asyncio.Queue(maxsize=100)

        # Statistics
        self.stats = {
            "segments_processed": 0,
            "elevenlabs_calls": 0,
            "cache_hits": 0,
            "threats_detected": 0,
            "distress_detected": 0,
            "processing_time_total_ms": 0.0,
        }

        logger.info("🚀 Enhanced Audio Pipeline initialized")
        logger.info("🌊 Ready for Mediterranean RF intelligence processing")

    async def process_audio_segment(self, segment: AudioSegment) -> ProcessingResult:
        """Process a single audio segment through the pipeline"""
        start_time = time.time()

        result = ProcessingResult(original_audio=segment, keywords_detected=[])

        try:
            # Step 1: Voice Activity Detection
            voice_segments = self.vad.detect_voice_activity(
                segment.data, segment.sample_rate
            )

            if not voice_segments:
                logger.debug("🔇 No voice activity detected, skipping segment")
                return result

            logger.info(f"🗣️ Voice activity: {len(voice_segments)} segments detected")

            # Step 2: Local noise suppression for real-time processing
            locally_cleaned = self.local_processor.apply_spectral_gating(
                segment.data, segment.sample_rate
            )

            # Step 3: Determine if ElevenLabs processing is needed
            # Use ElevenLabs for high-value or high-noise signals
            use_elevenlabs = (
                segment.signal_strength < -60  # Weak signal
                or segment.metadata
                and segment.metadata.get("priority") == "HIGH"
            )

            if use_elevenlabs:
                cleaned_audio, cache_hit = await self.elevenlabs.isolate_speech(
                    locally_cleaned, segment.sample_rate, quality="standard"
                )
                result.elevenlabs_used = True
                result.cleaned_audio = cleaned_audio

                if cache_hit:
                    self.stats["cache_hits"] += 1
                else:
                    self.stats["elevenlabs_calls"] += 1
            else:
                result.cleaned_audio = locally_cleaned

            # Step 4: Mock transcription (replace with actual Whisper)
            # In production: transcription = await whisper_transcribe(result.cleaned_audio)
            transcription = self._mock_transcription(result.cleaned_audio, segment)
            result.transcription = transcription

            # Step 5: Threat analysis
            if transcription:
                threat_analysis = self.threat_detector.analyze_transcript(transcription)
                result.threat_level = threat_analysis["threat_level"]
                result.language = threat_analysis["language_detected"]
                result.keywords_detected = (
                    threat_analysis["threat_keywords"]
                    + threat_analysis["distress_keywords"]
                )
                result.confidence = threat_analysis["confidence"]

                # Update statistics
                if threat_analysis["threat_keywords"]:
                    self.stats["threats_detected"] += 1
                if threat_analysis["distress_keywords"]:
                    self.stats["distress_detected"] += 1

            # Update processing statistics
            processing_time = (time.time() - start_time) * 1000
            result.processing_time_ms = processing_time
            self.stats["segments_processed"] += 1
            self.stats["processing_time_total_ms"] += processing_time

            logger.info(
                f"✅ Segment processed: {processing_time:.1f}ms, "
                f"Threat: {result.threat_level}, "
                f"Keywords: {len(result.keywords_detected)}"
            )

            return result

        except Exception as e:
            logger.error(f"💥 Pipeline processing failed: {e}")
            result.processing_time_ms = (time.time() - start_time) * 1000
            return result

    def _mock_transcription(self, audio_data: np.ndarray, segment: AudioSegment) -> str:
        """Mock transcription for testing (replace with actual Whisper)"""
        # Simulate different types of transmissions based on frequency
        freq = segment.frequency

        if 156e6 <= freq <= 162e6:  # Marine VHF
            transcriptions = [
                "Malta Coast Guard this is fishing vessel Gozo Star requesting weather update",
                "Mayday mayday this is motor yacht Blue Malta we are taking on water position 35.8 north 14.5 east",
                "Coast Guard be advised suspicious vessel heading towards Sicily channel no AIS transponder",
                "This is cargo ship Mediterranean Express requesting pilot for Valletta harbor approach",
            ]
        elif 118e6 <= freq <= 137e6:  # Aviation
            transcriptions = [
                "Malta Tower Air Malta 501 requesting clearance for takeoff runway 13",
                "Emergency emergency Cessna 9H-ABC engine failure requesting immediate landing",
                "Suspicious aircraft squawking 7500 hijack code southeast of Malta",
                "Military traffic unknown callsign encrypted communication detected",
            ]
        elif 88e6 <= freq <= 108e6:  # FM Radio
            transcriptions = [
                "Il-Ġurnata t-tajba Malta weather forecast strong winds expected",
                "Breaking news suspicious package found at Valletta waterfront",
                "Traffic update accident on Coast Road delays expected",
                "Local fisherman reports unusual vessel activity near Comino",
            ]
        else:
            transcriptions = [
                "Unknown transmission detected possible coded communication",
                "Digital signal analysis required frequency hopping detected",
                "Encrypted communication suspected criminal activity",
                "Weak signal transcription uncertain requires analysis",
            ]

        import random

        return random.choice(transcriptions)

    async def start_processing_loop(self):
        """Start the main processing loop"""
        logger.info("🔄 Starting audio processing loop...")

        while True:
            try:
                # Get audio segment from queue
                segment = await self.input_queue.get()

                # Process the segment
                result = await self.process_audio_segment(segment)

                # Add result to output queue
                await self.output_queue.put(result)

                # Mark task as done
                self.input_queue.task_done()

            except Exception as e:
                logger.error(f"Processing loop error: {e}")
                await asyncio.sleep(1)

    async def add_audio_segment(
        self,
        audio_data: np.ndarray,
        sample_rate: int,
        frequency: float,
        signal_strength: float,
        metadata: Dict = None,
    ):
        """Add audio segment for processing"""
        segment = AudioSegment(
            data=audio_data,
            sample_rate=sample_rate,
            timestamp=datetime.now(),
            frequency=frequency,
            signal_strength=signal_strength,
            metadata=metadata or {},
        )

        await self.input_queue.put(segment)

    async def get_results(self) -> AsyncGenerator[ProcessingResult, None]:
        """Get processing results as they become available"""
        while True:
            result = await self.output_queue.get()
            yield result

    def get_statistics(self) -> Dict:
        """Get pipeline statistics"""
        avg_processing_time = self.stats["processing_time_total_ms"] / max(
            1, self.stats["segments_processed"]
        )

        return {
            **self.stats,
            "average_processing_time_ms": avg_processing_time,
            "cache_hit_rate": (
                self.stats["cache_hits"]
                / max(1, self.stats["cache_hits"] + self.stats["elevenlabs_calls"])
            )
            * 100,
        }


# Example usage and testing
async def demo_pipeline():
    """Demonstrate the enhanced audio pipeline"""
    print(
        """
    🎯 Kenneth Enhanced Audio Pipeline Demo
    🌊 Mediterranean RF Intelligence Processing
    """
    )

    # Initialize pipeline (you'll need to provide your ElevenLabs API key)
    api_key = os.getenv("ELEVENLABS_API_KEY", "demo_key")
    pipeline = EnhancedAudioPipeline(api_key)

    # Start processing loop
    processing_task = asyncio.create_task(pipeline.start_processing_loop())

    # Simulate RF audio segments
    for i in range(5):
        # Generate mock RF audio data
        sample_rate = 22050
        duration = 3.0
        t = np.linspace(0, duration, int(sample_rate * duration))

        # Simulate different RF signals
        frequencies = [156.8e6, 121.5e6, 95.5e6, 433.92e6]  # Marine, Aviation, FM, ISM
        freq = frequencies[i % len(frequencies)]

        # Add noise to simulate RF conditions
        signal = np.sin(2 * np.pi * 1000 * t) + 0.5 * np.random.randn(len(t))
        signal_strength = -45 - np.random.randint(0, 30)  # -45 to -75 dBm

        print(f"📡 Adding segment {i+1}: {freq/1e6:.1f} MHz, {signal_strength} dBm")

        await pipeline.add_audio_segment(
            audio_data=signal,
            sample_rate=sample_rate,
            frequency=freq,
            signal_strength=signal_strength,
            metadata={"segment_id": i + 1, "priority": "HIGH" if i == 2 else "MEDIUM"},
        )

        await asyncio.sleep(0.5)

    # Process results
    print("\n🔄 Processing results:")
    processed_count = 0
    async for result in pipeline.get_results():
        processed_count += 1
        print(f"\n✅ Result {processed_count}:")
        print(f"   Frequency: {result.original_audio.frequency/1e6:.1f} MHz")
        print(f"   Processing time: {result.processing_time_ms:.1f}ms")
        print(f"   ElevenLabs used: {result.elevenlabs_used}")
        print(f"   Threat level: {result.threat_level}")
        print(f"   Language: {result.language}")
        print(f"   Transcription: {result.transcription}")
        print(f"   Keywords: {result.keywords_detected}")

        if processed_count >= 5:
            break

    # Show statistics
    print("\n📊 Pipeline Statistics:")
    stats = pipeline.get_statistics()
    for key, value in stats.items():
        print(f"   {key}: {value}")

    processing_task.cancel()


if __name__ == "__main__":
    asyncio.run(demo_pipeline())
