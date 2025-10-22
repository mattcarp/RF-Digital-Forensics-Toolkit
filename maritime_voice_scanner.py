#!/usr/bin/env python3
"""
Maritime Voice Scanner - Quick scan of key maritime frequencies for voice communications
Focused on finding actual voice traffic on maritime VHF channels
"""

import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from autonomous_voice_hunter import AutonomousVoiceHunter


class MaritimeVoiceScanner(AutonomousVoiceHunter):
    """Focused maritime voice scanner"""

    def __init__(self, use_real_rf=True):
        # Create session name for maritime scan
        session_name = f"maritime_voice_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        super().__init__(session_name=session_name, use_real_rf=use_real_rf)

        # Priority maritime channels for voice communications
        self.priority_maritime = {
            "Channel 16 (Emergency)": 156.800e6,  # Most active - international distress/calling
            "Channel 09 (Calling)": 156.450e6,  # Ship-to-ship calling frequency
            "Channel 13 (Bridge-to-Bridge)": 156.650e6,  # Navigation safety
            "Channel 22A (Coast Guard)": 157.100e6,  # Coast Guard working frequency
            "Channel 06 (Safety)": 156.300e6,  # Safety communications
            "Channel 08 (Commercial)": 156.400e6,  # Commercial intership
            "Channel 12 (Port Ops)": 156.600e6,  # Port operations
            "Channel 14 (Port Ops)": 156.700e6,  # Port operations
        }

        self.logger.info("🚢 Maritime Voice Scanner initialized")
        self.logger.info(f"   Priority channels: {len(self.priority_maritime)}")
        self.logger.info(
            f"   RF Mode: {'REAL HARDWARE' if self.use_real_rf else 'SIMULATION'}"
        )

    def scan_maritime_voices(self, scan_duration_minutes=30):
        """Focused scan of maritime channels looking for voice activity"""

        self.logger.info("\n🚢 Starting Maritime Voice Scan")
        self.logger.info(f"   Duration: {scan_duration_minutes} minutes")
        self.logger.info(f"   Scanning {len(self.priority_maritime)} priority channels")
        self.logger.info("=" * 70)

        start_time = datetime.now()
        end_time = start_time + timedelta(minutes=scan_duration_minutes)

        voices_found = []

        try:
            while True:
                # Check time limit
                if datetime.now() > end_time:
                    break

                # Scan each priority maritime channel
                for channel_name, frequency in self.priority_maritime.items():
                    current_time = datetime.now()
                    elapsed_minutes = (current_time - start_time).total_seconds() / 60

                    self.logger.info(
                        f"\n📡 [{elapsed_minutes:.1f}min] Scanning: {channel_name}"
                    )
                    self.logger.info(f"   Frequency: {frequency/1e6:.3f} MHz")

                    # Quick 10-second sample to check for voice
                    audio_sample = self.create_rf_sample(frequency, 10)
                    has_voice, voice_score = self.detect_voice_activity(
                        audio_sample, 48000
                    )

                    self.logger.info(f"   Voice Score: {voice_score:.3f}")

                    if has_voice:
                        self.logger.info(
                            "   ✅ VOICE DETECTED! Doing extended capture..."
                        )

                        # Extended 30-second capture
                        capture_file, capture_duration = self.extended_voice_capture(
                            channel_name.replace(" ", "_")
                            .replace("(", "")
                            .replace(")", ""),
                            frequency,
                            current_time,
                        )

                        if capture_file:
                            voices_found.append(
                                {
                                    "channel": channel_name,
                                    "frequency": frequency,
                                    "file": capture_file,
                                    "timestamp": current_time,
                                    "duration": capture_duration,
                                }
                            )

                            self.logger.info(
                                f"   🎉 Voice capture saved: {capture_file}"
                            )
                            self.logger.info(
                                f"   📊 Total voices found: {len(voices_found)}"
                            )

                        # Brief pause after voice activity
                        time.sleep(3)
                    else:
                        self.logger.info("   📻 No voice detected - channel quiet")

                    # Brief pause between channels
                    time.sleep(2)

                    # Check time again
                    if datetime.now() > end_time:
                        break

                if datetime.now() > end_time:
                    break

                # End of cycle pause
                self.logger.info(
                    "\n🔄 Completed channel cycle - starting next cycle..."
                )
                time.sleep(5)

        except KeyboardInterrupt:
            self.logger.info("\n👋 Maritime scan interrupted by user")

        # Final results
        self.maritime_scan_summary(voices_found, start_time)

        # Process any voice captures found
        if voices_found:
            self.process_maritime_voices(voices_found)

        return voices_found

    def maritime_scan_summary(self, voices_found, start_time):
        """Print maritime scan summary"""

        elapsed = datetime.now() - start_time

        self.logger.info("\n🚢 MARITIME VOICE SCAN COMPLETE")
        self.logger.info("=" * 60)
        self.logger.info("📊 Scan Results:")
        self.logger.info(f"   Total Runtime: {elapsed}")
        self.logger.info(f"   Voice Communications Found: {len(voices_found)}")
        self.logger.info(f"   Channels Scanned: {len(self.priority_maritime)}")
        self.logger.info(
            f"   Success Rate: {len(voices_found)/len(self.priority_maritime)*100:.1f}%"
        )

        if voices_found:
            self.logger.info("\n🎙️  Voice Communications Detected:")
            for i, voice in enumerate(voices_found, 1):
                self.logger.info(
                    f"   {i}. {voice['channel']} ({voice['frequency']/1e6:.3f} MHz)"
                )
                self.logger.info(f"      File: {Path(voice['file']).name}")
                self.logger.info(f"      Duration: {voice['duration']}s")
                self.logger.info(
                    f"      Time: {voice['timestamp'].strftime('%H:%M:%S')}"
                )

        self.logger.info(f"\n📁 All captures saved to: {self.session_dir}")

    def process_maritime_voices(self, voices_found):
        """Process maritime voice captures through ElevenLabs"""

        self.logger.info(
            f"\n🔧 Processing {len(voices_found)} maritime voice captures..."
        )

        try:
            sys.path.insert(0, "src")
            from elevenlabs_rf_processor import ElevenLabsRFProcessor

            processor = ElevenLabsRFProcessor()
            processed_count = 0

            for voice in voices_found:
                try:
                    self.logger.info(f"   Processing: {voice['channel']}")

                    result = processor.process_audio(voice["file"])

                    if result:
                        processed_count += 1
                        self.logger.info(f"   ✅ Clean voice isolated: {result}")
                    else:
                        self.logger.error("   ❌ Processing failed")

                except Exception as e:
                    self.logger.error(f"   ❌ Processing error: {e}")

            self.logger.info(
                f"✅ Processed {processed_count}/{len(voices_found)} maritime voices"
            )

        except Exception as e:
            self.logger.error(f"⚠️  Voice processing unavailable: {e}")
            self.logger.info(
                "   Set ELEVENLABS_API_KEY for crystal clear voice isolation"
            )


def main():
    """Main maritime voice scanner"""

    print("🚢 Maritime Voice Scanner")
    print("   Real-time scan of maritime VHF channels for voice communications")
    print("=" * 70)

    # Try with real RF first, fall back to simulation if needed
    try_real_rf = True

    try:
        scanner = MaritimeVoiceScanner(use_real_rf=try_real_rf)

        print("\n🎯 Maritime Voice Scanner Ready")
        print(
            f"   Mode: {'REAL SDRplay RF' if scanner.use_real_rf else 'SIMULATION MODE'}"
        )
        print("   Will scan key maritime channels every few seconds")
        print("   Looking for: Ship communications, Coast Guard, emergency calls")
        print(f"   Output: {scanner.session_dir}")

        # Get scan duration
        try:
            duration = input("\nScan duration in minutes (default 15): ").strip()
            duration = int(duration) if duration else 15
        except:
            duration = 15

        print(f"\n🚢 Starting maritime scan for {duration} minutes...")
        print("   Press Ctrl+C to stop early")

        # Run the scan
        voices = scanner.scan_maritime_voices(duration)

        print("\n🎉 Maritime scan complete!")
        if voices:
            print(f"   Found {len(voices)} voice communications")
            print(f"   Check {scanner.session_dir} for audio files")
        else:
            print("   No voice activity detected during scan period")

    except KeyboardInterrupt:
        print("\n👋 Scan stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
