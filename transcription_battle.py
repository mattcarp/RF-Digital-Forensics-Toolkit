#!/usr/bin/env python3
"""
TRANSCRIPTION BATTLE: OpenAI Whisper vs ElevenLabs Scribe
Testing on our cleaned Malta FM radio capture
"""

import json
import os
import subprocess
import time
from pathlib import Path


class TranscriptionBattle:
    def __init__(self):
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.elevenlabs_key = os.getenv(
            "ELEVENLABS_API_KEY", "sk_6030ad06f4e8d0c555b7ff7227c8c6077438c7985cf86ff5"
        )

    def test_whisper(self, audio_file: Path):
        """Test OpenAI Whisper transcription + translation"""

        print("\n" + "=" * 60)
        print("🎯 OPENAI WHISPER TEST")
        print("=" * 60)

        if not self.openai_key:
            print("❌ Need OPENAI_API_KEY environment variable!")
            print("   export OPENAI_API_KEY='your-key-here'")
            return None

        # Test 1: Transcribe in original language
        print("\n📝 Transcribing audio (original language)...")
        start_time = time.time()

        cmd_transcribe = [
            "curl",
            "-X",
            "POST",
            "https://api.openai.com/v1/audio/transcriptions",
            "-H",
            f"Authorization: Bearer {self.openai_key}",
            "-H",
            "Content-Type: multipart/form-data",
            "-F",
            f"file=@{audio_file}",
            "-F",
            "model=whisper-1",
            "-F",
            "response_format=verbose_json",
            "-F",
            "timestamp_granularities[]=word",
            "-F",
            "timestamp_granularities[]=segment",
        ]

        result = subprocess.run(cmd_transcribe, capture_output=True, text=True)
        transcribe_time = time.time() - start_time

        if result.returncode == 0:
            try:
                data = json.loads(result.stdout)
                print(f"✅ Success! (took {transcribe_time:.2f}s)")
                print(
                    f"\n🗣️ LANGUAGE DETECTED: {data.get('language', 'unknown').upper()}"
                )
                print(f"\n📜 TRANSCRIPTION:\n{data.get('text', '')}")

                # Show word-level timestamps if available
                if "words" in data and data["words"]:
                    print("\n⏱️ FIRST 5 WORDS WITH TIMESTAMPS:")
                    for word in data["words"][:5]:
                        print(
                            f"   [{word.get('start', 0):.2f}s] {word.get('word', '')}"
                        )

            except json.JSONDecodeError:
                print(f"❌ Failed to parse response: {result.stdout[:200]}")
        else:
            print(f"❌ Transcription failed: {result.stderr[:200]}")

        # Test 2: Translate to English
        print("\n🌍 Translating to English...")
        start_time = time.time()

        cmd_translate = [
            "curl",
            "-X",
            "POST",
            "https://api.openai.com/v1/audio/translations",
            "-H",
            f"Authorization: Bearer {self.openai_key}",
            "-H",
            "Content-Type: multipart/form-data",
            "-F",
            f"file=@{audio_file}",
            "-F",
            "model=whisper-1",
            "-F",
            "response_format=json",
        ]

        result = subprocess.run(cmd_translate, capture_output=True, text=True)
        translate_time = time.time() - start_time

        if result.returncode == 0:
            try:
                data = json.loads(result.stdout)
                print(f"✅ Success! (took {translate_time:.2f}s)")
                print(f"\n🇬🇧 ENGLISH TRANSLATION:\n{data.get('text', '')}")
            except json.JSONDecodeError:
                print(f"❌ Failed to parse response: {result.stdout[:200]}")
        else:
            print(f"❌ Translation failed: {result.stderr[:200]}")

        print(f"\n⚡ TOTAL WHISPER TIME: {transcribe_time + translate_time:.2f}s")

    def test_elevenlabs_scribe(self, audio_file: Path):
        """Test ElevenLabs Scribe transcription"""

        print("\n" + "=" * 60)
        print("🎯 ELEVENLABS SCRIBE TEST")
        print("=" * 60)

        print("\n📝 Transcribing with ElevenLabs Scribe...")
        start_time = time.time()

        # Note: Using the audio-to-text endpoint
        cmd = [
            "curl",
            "-X",
            "POST",
            "https://api.elevenlabs.io/v1/audio-to-text",
            "-H",
            f"xi-api-key: {self.elevenlabs_key}",
            "-F",
            f"audio=@{audio_file}",
            "-F",
            "model=scribe",
            "-F",
            "language=auto",  # Auto-detect language
            "-F",
            "timestamps=true",
            "-F",
            "speaker_diarization=true",
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        scribe_time = time.time() - start_time

        if result.returncode == 0:
            try:
                # Check if it's JSON or plain text
                if result.stdout.startswith("{"):
                    data = json.loads(result.stdout)
                    print(f"✅ Success! (took {scribe_time:.2f}s)")

                    if "text" in data:
                        print(f"\n📜 TRANSCRIPTION:\n{data['text']}")

                    if "language" in data:
                        print(f"\n🗣️ LANGUAGE: {data['language']}")

                    if "segments" in data:
                        print("\n⏱️ FIRST 3 SEGMENTS:")
                        for seg in data["segments"][:3]:
                            print(
                                f"   [{seg.get('start', 0):.2f}-{seg.get('end', 0):.2f}s] {seg.get('text', '')}"
                            )

                    if "speakers" in data:
                        print(f"\n👥 SPEAKERS DETECTED: {len(data['speakers'])}")
                else:
                    print(f"✅ Success! (took {scribe_time:.2f}s)")
                    print(f"\n📜 TRANSCRIPTION:\n{result.stdout}")

            except json.JSONDecodeError:
                print(f"📝 Response: {result.stdout[:500]}")
        else:
            print(f"❌ Failed: {result.stderr[:200]}")

        print(f"\n⚡ ELEVENLABS SCRIBE TIME: {scribe_time:.2f}s")


def main():
    """Run the transcription battle!"""

    battle = TranscriptionBattle()

    # Use our cleaned Malta FM audio
    test_files = [
        Path(
            "/private/tmp/elevenlabs_processed/malta_fm_final.mp3"
        ),  # Cleaned by ElevenLabs
        Path("/private/tmp/malta_fm.wav"),  # Original
    ]

    for audio_file in test_files:
        if audio_file.exists():
            print("\n" + "🎤" * 30)
            print(f"\n🎵 TESTING FILE: {audio_file.name}")
            print(f"   Size: {audio_file.stat().st_size / 1024:.1f} KB")
            print("\n" + "🎤" * 30)

            # Test both services
            battle.test_whisper(audio_file)
            battle.test_elevenlabs_scribe(audio_file)

            print("\n" + "=" * 60)
            print("🏆 COMPARISON SUMMARY")
            print("=" * 60)
            print(
                """
WHISPER ADVANTAGES:
✅ Translation to English built-in
✅ 99 languages including Maltese
✅ Word-level timestamps
✅ Proven accuracy

ELEVENLABS SCRIBE ADVANTAGES:
✅ Speaker diarization (who's talking)
✅ Already integrated with our pipeline
✅ Character-level timestamps
✅ Same API as audio isolation
            """
            )

            break  # Just test the first available file
    else:
        print("❌ No test audio files found!")
        print("   Need /private/tmp/malta_fm.wav or similar")


if __name__ == "__main__":
    # Check for API keys
    if not os.getenv("OPENAI_API_KEY"):
        print("\n⚠️  To test Whisper, set your OpenAI API key:")
        print("    export OPENAI_API_KEY='your-key-here'")
        print("\nYou mentioned you have an OpenAI account - let's use it!")

    main()
