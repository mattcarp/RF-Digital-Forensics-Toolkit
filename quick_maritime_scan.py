#!/usr/bin/env python3
"""
Quick Maritime Voice Scanner - Fast scan of active maritime channels
Designed to find real maritime voice communications quickly
"""

import sys
import time
from datetime import datetime
from pathlib import Path


from autonomous_voice_hunter import AutonomousVoiceHunter


def quick_maritime_scan(duration_minutes=5):
    """Quick scan of most active maritime channels"""

    print("🚢 Quick Maritime Voice Scanner")
    print(f"   Scanning for {duration_minutes} minutes")
    print("=" * 60)

    # Initialize hunter
    hunter = AutonomousVoiceHunter(
        session_name=f"quick_maritime_{datetime.now().strftime('%H%M%S')}",
        use_real_rf=True,  # Try real RF first, fallback to simulation
    )

    # Most active maritime channels (in order of priority)
    priority_channels = [
        ("Channel 16 Emergency", 156.800e6),  # International emergency/calling
        ("Channel 09 Calling", 156.450e6),  # Ship-to-ship calling
        ("Channel 13 Bridge", 156.650e6),  # Bridge-to-bridge navigation
        ("Channel 22A Coast Guard", 157.100e6),  # Coast Guard working
        ("Channel 06 Safety", 156.300e6),  # Safety communications
    ]

    print(f"🎯 Scanning {len(priority_channels)} priority maritime channels")
    print(f"📁 Output directory: {hunter.session_dir}")

    if hunter.use_real_rf:
        print("🔥 Using REAL SDRplay RF capture!")
    else:
        print("⚠️  Using simulation mode (install SDRplay drivers for real RF)")

    voices_found = []
    start_time = datetime.now()

    try:
        cycles = 0
        while (datetime.now() - start_time).total_seconds() < duration_minutes * 60:
            cycles += 1
            print(f"\n🔄 Scan Cycle {cycles}")

            for channel_name, frequency in priority_channels:
                elapsed = (datetime.now() - start_time).total_seconds()
                if elapsed >= duration_minutes * 60:
                    break

                print(
                    f"\n📡 [{elapsed/60:.1f}min] {channel_name} ({frequency/1e6:.3f} MHz)"
                )

                # Quick 8-second sample
                audio_sample = hunter.create_rf_sample(frequency, 8)
                has_voice, voice_score = hunter.detect_voice_activity(
                    audio_sample, 48000
                )

                print(
                    f"   Voice Score: {voice_score:.4f} (threshold: {hunter.voice_threshold})"
                )

                if has_voice:
                    print("   ✅ VOICE DETECTED! Extended capture...")

                    # Do 30-second extended capture
                    capture_file, duration = hunter.extended_voice_capture(
                        channel_name.replace(" ", "_"), frequency, datetime.now()
                    )

                    if capture_file:
                        voices_found.append(
                            {
                                "channel": channel_name,
                                "frequency": frequency,
                                "file": capture_file,
                                "score": voice_score,
                            }
                        )
                        print(f"   🎉 Saved: {Path(capture_file).name}")

                    time.sleep(2)  # Brief pause after voice
                else:
                    print("   📻 Channel quiet")

                time.sleep(1)  # Brief pause between channels

    except KeyboardInterrupt:
        print("\n👋 Scan stopped by user")

    # Results
    elapsed = datetime.now() - start_time
    print("\n🚢 QUICK MARITIME SCAN COMPLETE")
    print("=" * 50)
    print(f"⏱️  Runtime: {elapsed}")
    print(f"🎙️  Voices Found: {len(voices_found)}")

    if voices_found:
        print("\n📋 Voice Communications Detected:")
        for i, voice in enumerate(voices_found, 1):
            print(f"   {i}. {voice['channel']} ({voice['frequency']/1e6:.3f} MHz)")
            print(f"      Score: {voice['score']:.4f}")
            print(f"      File: {Path(voice['file']).name}")
    else:
        print("   No voice activity detected")
        if not hunter.use_real_rf:
            print("   (Try installing SDRplay drivers for real RF capture)")

    print(f"\n📁 All files saved to: {hunter.session_dir}")

    # Process through ElevenLabs if voices found
    if voices_found:
        try:
            print(
                f"\n🔧 Processing {len(voices_found)} voice captures through ElevenLabs..."
            )

            sys.path.insert(0, "src")
            from elevenlabs_rf_processor import ElevenLabsRFProcessor

            processor = ElevenLabsRFProcessor()

            for voice in voices_found:
                print(f"   Processing: {voice['channel']}")
                result = processor.process_audio(voice["file"])
                if result:
                    print(f"   ✅ Clean audio: {result}")

        except Exception as e:
            print(f"   ⚠️  ElevenLabs processing: {e}")
            print("   Set ELEVENLABS_API_KEY for voice isolation")

    return voices_found


def main():
    """Main entry point"""

    print("🚢 Quick Maritime Voice Scanner")
    print("   Fast scan of high-activity maritime channels")
    print("=" * 60)

    # Get scan duration
    try:
        duration = input("Scan duration in minutes (default 5): ").strip()
        duration = int(duration) if duration else 5
    except:
        duration = 5

    print(f"\n🎯 Starting {duration}-minute maritime scan...")
    print("   Press Ctrl+C to stop early")

    voices = quick_maritime_scan(duration)

    if voices:
        print(f"\n🎉 Success! Found {len(voices)} maritime voice communications")
    else:
        print("\n📻 No voice activity during scan period")
        print("   Try a longer duration or check SDRplay connection")


if __name__ == "__main__":
    main()
