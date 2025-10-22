#!/usr/bin/env python3
"""
Enhanced Maltese Speech Intelligence System
Compares transcription vs translation for Mediterranean RF captures
Optimized for Malta's multilingual environment (Maltese/English/Italian)
"""

import json
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from openai import OpenAI

# Initialize OpenAI client
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))


@dataclass
class TranscriptionResult:
    """Container for transcription results with metadata"""

    audio_file: str
    original_text: str
    english_text: str
    detected_language: str
    confidence: float
    duration: float
    processing_time: float
    keywords_found: List[str]
    threat_level: str  # LOW, MEDIUM, HIGH, CRITICAL


class MalteseIntelligenceSystem:
    """
    Advanced transcription system for Malta RF intercepts
    Handles Maltese, English, Italian, and mixed language content
    """

    # Maritime/Aviation emergency keywords
    EMERGENCY_KEYWORDS = {
        "english": [
            "mayday",
            "pan-pan",
            "emergency",
            "distress",
            "help",
            "accident",
            "collision",
            "fire",
            "sinking",
            "medical",
        ],
        "maltese": [
            "għajnuna",
            "emerġenza",
            "periklu",
            "nar",
            "inċident",
            "korriment",
            "morda",
            "mgħaġġel",
        ],  # Maltese emergency terms
        "italian": [
            "aiuto",
            "emergenza",
            "pericolo",
            "fuoco",
            "incidente",
            "affondamento",
            "collisione",
        ],  # Italian emergency terms
        "maritime": [
            "man overboard",
            "taking water",
            "engine failure",
            "lost steering",
            "request assistance",
            "tow needed",
        ],
    }

    # Suspicious activity keywords
    SUSPICIOUS_KEYWORDS = {
        "general": [
            "smuggling",
            "illegal",
            "contraband",
            "unregistered",
            "no papers",
            "false flag",
            "suspicious",
            "intercept",
        ],
        "maltese": ["kuntrabandu", "illegali", "suspettuż", "falz"],
        "codes": ["package", "delivery", "cargo", "shipment", "transfer"],
    }

    def __init__(self):
        self.results_dir = Path("transcription_results")
        self.results_dir.mkdir(exist_ok=True)

    def transcribe_with_language(self, audio_file: Path, language: str = None) -> dict:
        """
        Transcribe audio with optional language hint

        Args:
            audio_file: Path to audio file
            language: ISO code (mt, en, it) or None for auto-detect
        """
        with open(audio_file, "rb") as f:
            params = {
                "model": "whisper-1",
                "file": f,
                "response_format": "verbose_json",
                "timestamp_granularities": ["segment", "word"],
            }

            # Add language hint if provided
            if language:
                params["language"] = language

            result = client.audio.transcriptions.create(**params)

        return result

    def translate_to_english(self, audio_file: Path) -> dict:
        """Translate any language audio to English"""
        with open(audio_file, "rb") as f:
            result = client.audio.translations.create(
                model="whisper-1", file=f, response_format="verbose_json"
            )
        return result

    def detect_keywords(self, text: str) -> Tuple[List[str], str]:
        """
        Detect emergency and suspicious keywords
        Returns: (keywords_found, threat_level)
        """
        if not text:
            return [], "LOW"

        text_lower = text.lower()
        keywords_found = []

        # Check emergency keywords (all languages)
        for lang, words in self.EMERGENCY_KEYWORDS.items():
            for word in words:
                if word in text_lower:
                    keywords_found.append(f"{word} ({lang})")

        # Check suspicious keywords
        for category, words in self.SUSPICIOUS_KEYWORDS.items():
            for word in words:
                if word in text_lower:
                    keywords_found.append(f"{word} (suspicious)")

        # Determine threat level
        if any("mayday" in kw.lower() for kw in keywords_found):
            threat_level = "CRITICAL"
        elif keywords_found and any(
            "emergency" in kw.lower() or "għajnuna" in kw.lower()
            for kw in keywords_found
        ):
            threat_level = "HIGH"
        elif keywords_found:
            threat_level = "MEDIUM"
        else:
            threat_level = "LOW"

        return keywords_found, threat_level

    def compare_transcription_methods(self, audio_file: Path) -> TranscriptionResult:
        """
        Compare different transcription approaches:
        1. Auto-detect language
        2. Force Maltese (mt)
        3. Force English (en)
        4. Translate to English
        """
        print(f"\n🔬 Analyzing: {audio_file.name}")
        print("=" * 60)

        start_time = time.time()
        results = {}

        # Method 1: Auto-detect
        print("1️⃣  Auto-detecting language...")
        try:
            auto_result = self.transcribe_with_language(audio_file)
            results["auto"] = auto_result
            print(f"   ✓ Detected: {auto_result.language}")
            print(f"   📝 Text: {auto_result.text[:100]}...")
        except Exception as e:
            print(f"   ✗ Error: {e}")
            results["auto"] = None

        # Method 2: Force Maltese
        print("\n2️⃣  Forcing Maltese (mt) language...")
        try:
            mt_result = self.transcribe_with_language(audio_file, language="mt")
            results["maltese"] = mt_result
            print("   ✓ Transcribed as Maltese")
            print(f"   📝 Text: {mt_result.text[:100]}...")
        except Exception as e:
            print(f"   ✗ Error: {e}")
            results["maltese"] = None

        # Method 3: Force English
        print("\n3️⃣  Forcing English (en) language...")
        try:
            en_result = self.transcribe_with_language(audio_file, language="en")
            results["english"] = en_result
            print("   ✓ Transcribed as English")
            print(f"   📝 Text: {en_result.text[:100]}...")
        except Exception as e:
            print(f"   ✗ Error: {e}")
            results["english"] = None

        # Method 4: Translate to English
        print("\n4️⃣  Translating to English...")
        try:
            translate_result = self.translate_to_english(audio_file)
            results["translated"] = translate_result
            print(
                f"   ✓ Translated from {translate_result.language if hasattr(translate_result, 'language') else 'unknown'}"
            )
            print(f"   📝 Text: {translate_result.text[:100]}...")
        except Exception as e:
            print(f"   ✗ Error: {e}")
            results["translated"] = None

        processing_time = time.time() - start_time

        # Determine best result
        best_result = results.get("auto") or results.get("translated")
        if best_result:
            keywords, threat_level = self.detect_keywords(best_result.text)

            return TranscriptionResult(
                audio_file=str(audio_file),
                original_text=(
                    results.get("auto", {}).text if results.get("auto") else ""
                ),
                english_text=(
                    results.get("translated", {}).text
                    if results.get("translated")
                    else ""
                ),
                detected_language=(
                    best_result.language
                    if hasattr(best_result, "language")
                    else "unknown"
                ),
                confidence=(
                    best_result.confidence
                    if hasattr(best_result, "confidence")
                    else 0.0
                ),
                duration=(
                    best_result.duration if hasattr(best_result, "duration") else 0.0
                ),
                processing_time=processing_time,
                keywords_found=keywords,
                threat_level=threat_level,
            )

        return None

    def analyze_segments(self, result: dict) -> List[Dict]:
        """Extract interesting segments with timestamps"""
        segments_analysis = []

        if hasattr(result, "segments"):
            for segment in result.segments:
                # Check each segment for keywords
                seg_keywords, seg_threat = self.detect_keywords(segment.text)

                if (
                    seg_keywords or len(segment.text.split()) > 5
                ):  # Keep interesting segments
                    segments_analysis.append(
                        {
                            "start": segment.start,
                            "end": segment.end,
                            "text": segment.text,
                            "keywords": seg_keywords,
                            "threat_level": seg_threat,
                        }
                    )

        return segments_analysis

    def generate_intelligence_report(self, results: List[TranscriptionResult]) -> str:
        """Generate comprehensive intelligence report"""
        report = []
        report.append("=" * 70)
        report.append("🇲🇹 MALTA RF INTELLIGENCE REPORT")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 70)

        # Summary statistics
        total_duration = sum(r.duration for r in results if r)
        critical_count = sum(1 for r in results if r and r.threat_level == "CRITICAL")
        high_count = sum(1 for r in results if r and r.threat_level == "HIGH")

        report.append("\n📊 SUMMARY:")
        report.append(f"  Files Processed: {len(results)}")
        report.append(f"  Total Audio Duration: {total_duration:.1f} seconds")
        report.append(f"  Critical Threats: {critical_count}")
        report.append(f"  High Priority: {high_count}")

        # Language distribution
        languages = {}
        for r in results:
            if r and r.detected_language:
                languages[r.detected_language] = (
                    languages.get(r.detected_language, 0) + 1
                )

        report.append("\n🌍 LANGUAGES DETECTED:")
        for lang, count in languages.items():
            lang_name = {
                "mt": "Maltese",
                "en": "English",
                "it": "Italian",
                "ar": "Arabic",
            }.get(lang, lang)
            report.append(f"  {lang_name}: {count} files")

        # Detailed results
        report.append("\n" + "=" * 70)
        report.append("📋 DETAILED ANALYSIS:")
        report.append("=" * 70)
        for i, result in enumerate(results, 1):
            if not result:
                continue

            report.append(f"\n📻 File {i}: {Path(result.audio_file).name}")
            report.append(f"  Language: {result.detected_language}")
            report.append(f"  Duration: {result.duration:.1f}s")
            report.append(f"  Threat Level: {result.threat_level}")

            if result.keywords_found:
                report.append(f"  🚨 Keywords: {', '.join(result.keywords_found)}")

            report.append("\n  Original Text:")
            report.append(f"  {'-' * 50}")
            report.append(f"  {result.original_text[:200]}...")

            if result.english_text and result.english_text != result.original_text:
                report.append("\n  English Translation:")
                report.append(f"  {'-' * 50}")
                report.append(f"  {result.english_text[:200]}...")

        return "\n".join(report)

    def save_results(self, results: List[TranscriptionResult]):
        """Save results to JSON and text report"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save JSON data
        json_file = self.results_dir / f"transcription_{timestamp}.json"
        json_data = []
        for r in results:
            if r:
                json_data.append(
                    {
                        "file": r.audio_file,
                        "original": r.original_text,
                        "english": r.english_text,
                        "language": r.detected_language,
                        "duration": r.duration,
                        "keywords": r.keywords_found,
                        "threat": r.threat_level,
                    }
                )

        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)

        # Save text report
        report_file = self.results_dir / f"intelligence_report_{timestamp}.txt"
        report = self.generate_intelligence_report(results)
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(report)

        print("\n💾 Results saved:")
        print(f"   JSON: {json_file}")
        print(f"   Report: {report_file}")


def main():
    """Main execution function"""
    print("=" * 70)
    print("🇲🇹 MALTA RF SIGNAL INTELLIGENCE SYSTEM")
    print("Advanced Maltese/English/Italian Transcription & Analysis")
    print("=" * 70)
    # Check API key
    if not os.environ.get("OPENAI_API_KEY"):
        print("\n❌ ERROR: OpenAI API key not found!")
        print("Please set: export OPENAI_API_KEY='your-key-here'")
        sys.exit(1)

    # Initialize system
    system = MalteseIntelligenceSystem()

    # Find audio files to process
    audio_dirs = [Path("audio_samples"), Path("cleaned"), Path(".")]

    audio_files = []
    for dir_path in audio_dirs:
        if dir_path.exists():
            # Look for cleaned/processed audio files
            for pattern in [
                "*after*.wav",
                "*after*.mp3",
                "*cleaned*.wav",
                "marine*.wav",
            ]:
                audio_files.extend(dir_path.glob(pattern))

    if not audio_files:
        print("\n⚠️  No audio files found!")
        print("Looking for files matching:")
        print("  - audio_samples/*after*.wav/mp3")
        print("  - cleaned/*cleaned*.wav")
        print("  - marine*.wav")
        sys.exit(1)

    print(f"\n📂 Found {len(audio_files)} audio files to process")

    # Process each file
    results = []
    for audio_file in audio_files:
        try:
            result = system.compare_transcription_methods(audio_file)
            if result:
                results.append(result)

                # Show immediate alert for critical findings
                if result.threat_level in ["CRITICAL", "HIGH"]:
                    print(f"\n🚨 ALERT: {result.threat_level} threat detected!")
                    print(f"   Keywords: {', '.join(result.keywords_found)}")

        except Exception as e:
            print(f"\n❌ Error processing {audio_file.name}: {e}")
            continue

    # Generate and save report
    if results:
        print("\n" + "=" * 70)
        print("📊 FINAL INTELLIGENCE REPORT")
        print("=" * 70)

        report = system.generate_intelligence_report(results)
        print(report)

        system.save_results(results)

        # Alert summary
        critical_files = [r for r in results if r.threat_level == "CRITICAL"]
        if critical_files:
            print("\n" + "🚨" * 10)
            print("CRITICAL COMMUNICATIONS DETECTED!")
            print("Immediate action required for:")
            for cf in critical_files:
                print(f"  - {Path(cf.audio_file).name}")
            print("🚨" * 10)
    else:
        print("\n⚠️  No results to report")

    print("\n✅ Analysis complete!")


if __name__ == "__main__":
    main()
