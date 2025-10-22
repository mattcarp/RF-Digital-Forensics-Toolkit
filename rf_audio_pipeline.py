#!/usr/bin/env python3
"""
RF Signal Audio Processing Pipeline
Integrates RF capture → Noise Suppression → Speech-to-Text
"""

import argparse
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
import soundfile as sf
import whisper

from elevenlabs_processor import (ElevenLabsProcessor, ProcessingQuality,
                                  RFNoisePreprocessor)


class RFAudioPipeline:
    """Complete pipeline for RF audio processing and transcription"""
    
    def __init__(self, elevenlabs_api_key: Optional[str] = None):
        """Initialize the processing pipeline"""
        self.rf_preprocessor = RFNoisePreprocessor()
        self.elevenlabs = ElevenLabsProcessor(api_key=elevenlabs_api_key)
        self.whisper_model = None
        
        # Results storage
        self.results_dir = Path("results")
        self.results_dir.mkdir(exist_ok=True)
    
    def load_whisper(self, model_size: str = "base"):
        """Load OpenAI Whisper model for transcription"""
        print(f"🎤 Loading Whisper {model_size} model...")
        self.whisper_model = whisper.load_model(model_size)
        print("✅ Whisper loaded")
    
    async def process_rf_capture(
        self,
        input_file: str,
        output_dir: Optional[str] = None,
        quality: ProcessingQuality = ProcessingQuality.STANDARD,
        transcribe: bool = True,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process RF captured audio through the complete pipeline.
        
        Args:
            input_file: Path to RF captured audio
            output_dir: Where to save processed files
            quality: ElevenLabs processing quality
            transcribe: Whether to transcribe the audio
            metadata: RF capture metadata (frequency, mode, etc.)
        
        Returns:
            Dict with processing results and transcription
        """        results = {
            "input_file": input_file,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {},
            "processing": {}
        }
        
        # Setup output directory
        if output_dir:
            output_path = Path(output_dir)
        else:
            output_path = self.results_dir / datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path.mkdir(parents=True, exist_ok=True)
        
        try:
            # Step 1: Load original audio
            print(f"\n📡 Processing: {input_file}")
            audio_data, sample_rate = sf.read(input_file)
            results["processing"]["original_duration"] = len(audio_data) / sample_rate
            
            # Step 2: RF-specific preprocessing
            preprocessed = self.rf_preprocessor.preprocess(audio_data)
            preprocess_path = output_path / "preprocessed.wav"
            sf.write(preprocess_path, preprocessed, sample_rate)
            results["processing"]["preprocessed"] = str(preprocess_path)
            
            # Step 3: ElevenLabs noise suppression
            # Save preprocessed for API
            temp_path = output_path / "temp_for_api.wav"
            sf.write(temp_path, preprocessed, sample_rate)
            
            clean_audio, clean_sr = await self.elevenlabs.process_audio(
                str(temp_path),
                quality=quality
            )
            
            # Save cleaned audio
            clean_path = output_path / "cleaned.wav"
            sf.write(clean_path, clean_audio, clean_sr)
            results["processing"]["cleaned"] = str(clean_path)
            temp_path.unlink()  # Remove temp file            
            # Step 4: Transcription (if requested)
            if transcribe and self.whisper_model:
                print("📝 Transcribing audio...")
                transcription = self.whisper_model.transcribe(
                    str(clean_path),
                    language=None,  # Auto-detect
                    task="transcribe"
                )
                
                results["transcription"] = {
                    "text": transcription["text"],
                    "language": transcription.get("language", "unknown"),
                    "segments": transcription.get("segments", [])
                }
                
                # Save transcription
                transcript_path = output_path / "transcription.json"
                with open(transcript_path, 'w') as f:
                    json.dump(results["transcription"], f, indent=2)
                
                # Also save plain text
                text_path = output_path / "transcription.txt"
                with open(text_path, 'w') as f:
                    f.write(transcription["text"])
                
                print(f"📜 Transcription: {transcription['text'][:100]}...")
            
            # Step 5: Signal analysis
            results["analysis"] = {
                "snr_improvement": self._calculate_snr_improvement(
                    audio_data, clean_audio
                ),
                "noise_reduction_db": self._estimate_noise_reduction(
                    audio_data, clean_audio
                )
            }
            
            # Save results JSON
            results_path = output_path / "results.json"
            with open(results_path, 'w') as f:
                json.dump(results, f, indent=2)
            
            print(f"\n✅ Processing complete! Results saved to: {output_path}")
            
        except Exception as e:
            results["error"] = str(e)
            print(f"❌ Error: {e}")
        
        return results    
    def _calculate_snr_improvement(self, original: np.ndarray, cleaned: np.ndarray) -> float:
        """Calculate SNR improvement in dB"""
        # Simplified SNR calculation
        original_power = np.mean(original ** 2)
        cleaned_power = np.mean(cleaned ** 2)
        
        if original_power > 0:
            return 10 * np.log10(cleaned_power / original_power)
        return 0.0
    
    def _estimate_noise_reduction(self, original: np.ndarray, cleaned: np.ndarray) -> float:
        """Estimate noise reduction in dB"""
        # Calculate noise as difference
        if len(original) == len(cleaned):
            noise = original - cleaned
            noise_power = np.mean(noise ** 2)
            original_power = np.mean(original ** 2)
            
            if original_power > 0 and noise_power > 0:
                return 10 * np.log10(original_power / noise_power)
        return 0.0

async def main():
    """Command-line interface for RF audio processing"""
    parser = argparse.ArgumentParser(
        description="Process RF captured audio with ElevenLabs noise suppression"
    )
    parser.add_argument("input", help="Input audio file from RF capture")
    parser.add_argument("-o", "--output", help="Output directory")
    parser.add_argument(
        "-q", "--quality", 
        choices=["draft", "standard", "high"],
        default="standard",
        help="Processing quality"
    )
    parser.add_argument(
        "--no-transcribe", 
        action="store_true",
        help="Skip transcription"
    )
    parser.add_argument(
        "--whisper-model",
        choices=["tiny", "base", "small", "medium", "large"],
        default="base",
        help="Whisper model size"
    )
    parser.add_argument(
        "--frequency",
        type=float,
        help="RF capture frequency in MHz"
    )
    parser.add_argument(
        "--mode",
        help="Demodulation mode (FM, AM, SSB, etc.)"
    )    
    args = parser.parse_args()
    
    # Build metadata
    metadata = {}
    if args.frequency:
        metadata["frequency_mhz"] = args.frequency
    if args.mode:
        metadata["demodulation_mode"] = args.mode
    
    # Initialize pipeline
    pipeline = RFAudioPipeline()
    
    # Load Whisper if needed
    if not args.no_transcribe:
        pipeline.load_whisper(args.whisper_model)
    
    # Process audio
    quality = ProcessingQuality[args.quality.upper()]
    results = await pipeline.process_rf_capture(
        args.input,
        output_dir=args.output,
        quality=quality,
        transcribe=not args.no_transcribe,
        metadata=metadata
    )
    
    # Print summary
    print("\n" + "="*50)
    print("📊 PROCESSING SUMMARY")
    print("="*50)
    
    if "transcription" in results:
        print(f"Language: {results['transcription']['language']}")
        print(f"Text: {results['transcription']['text'][:200]}")
    
    if "analysis" in results:
        print(f"SNR Improvement: {results['analysis']['snr_improvement']:.2f} dB")
        print(f"Noise Reduction: {results['analysis']['noise_reduction_db']:.2f} dB")
    
    print("\n✨ Pipeline complete!")

if __name__ == "__main__":
    asyncio.run(main())