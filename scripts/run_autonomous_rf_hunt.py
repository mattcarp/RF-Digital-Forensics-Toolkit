#!/usr/bin/env python3
"""
Autonomous RF Hunt CLI Launcher
Command-line interface with preflight checks and session management
"""

import argparse
import sys
import os
import time
from pathlib import Path
from datetime import datetime
import signal
import json

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from autonomous_voice_hunter import AutonomousVoiceHunter
from maritime_aviation_capture import SDRPlayCapture
from config.autonomous_hunter_config import ConfigManager, load_config_from_env


class AutonomousHuntLauncher:
    """CLI launcher with preflight checks and session management"""

    def __init__(self):
        self.hunter = None
        self.config_manager = ConfigManager()
        self.interrupted = False

        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle graceful shutdown"""
        self.interrupted = True
        print(f"\n👋 Received signal {signum} - shutting down gracefully...")

        if self.hunter:
            print("   Finalizing current session...")
            try:
                self.hunter.final_summary()
                self.hunter.process_all_captures()
            except Exception as e:
                print(f"   Error during shutdown: {e}")

        sys.exit(0)

    def preflight_checks(self, config) -> bool:
        """Run comprehensive preflight checks"""
        print("🔍 Running Preflight Checks")
        print("=" * 50)

        checks_passed = 0
        total_checks = 5

        # 1. Check Python version
        if sys.version_info >= (3, 8):
            print("✅ Python version: OK (>= 3.8)")
            checks_passed += 1
        else:
            print(f"❌ Python version: {sys.version_info} (requires >= 3.8)")

        # 2. Check required packages
        required_packages = ['numpy', 'scipy', 'soundfile', 'pathlib']
        packages_ok = True

        for package in required_packages:
            try:
                __import__(package)
            except ImportError:
                print(f"❌ Missing package: {package}")
                packages_ok = False

        if packages_ok:
            print("✅ Required packages: OK")
            checks_passed += 1

        # 3. Check output directory
        output_dir = Path(config.session.output_base_dir)
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            print(f"✅ Output directory: OK ({output_dir})")
            checks_passed += 1
        except Exception as e:
            print(f"❌ Output directory creation failed: {e}")

        # 4. Check hardware (if enabled)
        if config.hardware.use_real_rf:
            sdr = SDRPlayCapture()
            is_valid, message = sdr.validate_hardware_setup()

            if is_valid:
                print(f"✅ SDRplay hardware: OK")
                checks_passed += 1
            else:
                print(f"⚠️  SDRplay hardware: {message}")
                print("   Warning: Will show 'could not receive audio signal' errors")
                print("   Consider running with --simulation flag for testing")
                checks_passed += 1  # Still OK to continue - let runtime handle errors
        else:
            print("✅ Hardware check: Skipped (simulation mode)")
            checks_passed += 1

        # 5. Check ElevenLabs API (if enabled)
        if config.session.enable_elevenlabs_processing:
            api_key = os.environ.get('ELEVENLABS_API_KEY')
            if api_key:
                print("✅ ElevenLabs API: Key found")
                checks_passed += 1
            else:
                if config.session.require_elevenlabs_api_key:
                    print("❌ ElevenLabs API: Key required but not found")
                else:
                    print("⚠️  ElevenLabs API: Key not found (processing disabled)")
                    config.session.enable_elevenlabs_processing = False
                    checks_passed += 1
        else:
            print("✅ ElevenLabs API: Skipped (processing disabled)")
            checks_passed += 1

        # Summary
        print("\n" + "=" * 50)
        if checks_passed == total_checks:
            print("✅ All preflight checks passed!")
            return True
        else:
            print(f"⚠️  {checks_passed}/{total_checks} preflight checks passed")
            if checks_passed >= 3:  # Minimum viable checks
                print("   Continuing with reduced functionality...")
                return True
            else:
                print("   Too many critical failures - aborting")
                return False

    def create_session_info(self, session_name: str, config) -> dict:
        """Create session information file"""
        session_info = {
            'session_name': session_name,
            'start_time': datetime.now().isoformat(),
            'configuration': {
                'hardware': {
                    'use_real_rf': config.hardware.use_real_rf,
                    'sdr_gain': config.hardware.sdr_gain,
                },
                'vad': {
                    'voice_threshold': config.vad.voice_threshold,
                    'quick_sample_duration': config.vad.quick_sample_duration,
                    'extended_capture_duration': config.vad.extended_capture_duration,
                },
                'session': {
                    'max_runtime_hours': config.session.max_runtime_hours,
                    'summary_interval_minutes': config.session.summary_interval_minutes,
                }
            },
            'frequencies': {
                'maritime_count': len(config.frequencies.maritime_frequencies),
                'aviation_count': len(config.frequencies.aviation_frequencies),
                'high_priority_maritime': config.frequencies.high_priority_maritime,
                'high_priority_aviation': config.frequencies.high_priority_aviation,
                'digital_only': config.frequencies.digital_only_channels,
            },
            'environment': {
                'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
                'platform': os.name,
                'elevenlabs_available': bool(os.environ.get('ELEVENLABS_API_KEY')),
            }
        }

        return session_info

    def run_autonomous_hunt(self, args):
        """Run the autonomous hunt with configuration"""
        print("🎯 Autonomous RF Voice Hunter")
        print("   Extended unattended scanning for maritime and aviation voice communications")
        print("=" * 80)

        # Load configuration
        if args.config_file:
            config_manager = ConfigManager(Path(args.config_file))
            config = config_manager.load_config()
        else:
            config = load_config_from_env()

        # Apply command-line overrides
        if args.use_simulation:
            config.hardware.use_real_rf = False

        if args.runtime_hours:
            config.session.max_runtime_hours = args.runtime_hours

        if args.voice_threshold:
            config.vad.voice_threshold = args.voice_threshold

        if args.gain:
            config.hardware.sdr_gain = args.gain

        if args.output_dir:
            config.session.output_base_dir = args.output_dir

        # Run preflight checks
        if not args.skip_preflight:
            if not self.preflight_checks(config):
                return False

        # Create session
        session_name = args.session_name or f"{config.session.session_name_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        print(f"\n🚀 Starting Autonomous Hunt Session")
        print(f"   Session: {session_name}")
        print(f"   Mode: {'Real RF Hardware' if config.hardware.use_real_rf else 'Simulation'}")
        print(f"   Max Runtime: {config.session.max_runtime_hours} hours")
        print(f"   Voice Threshold: {config.vad.voice_threshold}")
        print(f"   Output Directory: {config.session.output_base_dir}")
        print(f"   ElevenLabs Processing: {'Enabled' if config.session.enable_elevenlabs_processing else 'Disabled'}")

        # Create session info file
        session_info = self.create_session_info(session_name, config)
        session_dir = Path(config.session.output_base_dir) / session_name
        session_dir.mkdir(parents=True, exist_ok=True)

        with open(session_dir / "session_info.json", 'w') as f:
            json.dump(session_info, f, indent=2)

        # Initialize hunter with configuration
        try:
            self.hunter = AutonomousVoiceHunter(
                session_name=session_name,
                use_real_rf=config.hardware.use_real_rf,
                sdr_gain=config.hardware.sdr_gain
            )

            # Apply configuration to hunter
            self.hunter.voice_threshold = config.vad.voice_threshold
            self.hunter.quick_sample_duration = config.vad.quick_sample_duration
            self.hunter.extended_capture_duration = config.vad.extended_capture_duration
            self.hunter.max_runtime_hours = config.session.max_runtime_hours
            self.hunter.summary_interval = config.session.summary_interval_minutes
            self.hunter.pause_between_freqs = config.session.pause_between_freqs

            # Update frequency lists from config
            self.hunter.maritime_frequencies = {
                name: freq * 1e6 for name, freq in config.frequencies.maritime_frequencies.items()
            }
            self.hunter.aviation_frequencies = {
                name: freq * 1e6 for name, freq in config.frequencies.aviation_frequencies.items()
            }
            self.hunter.high_priority_maritime = config.frequencies.high_priority_maritime
            self.hunter.high_priority_aviation = config.frequencies.high_priority_aviation
            self.hunter.digital_only_channels = config.frequencies.digital_only_channels

        except Exception as e:
            print(f"❌ Failed to initialize hunter: {e}")
            return False

        # Start the hunt
        print("\n" + "=" * 80)
        print("🎯 AUTONOMOUS HUNT STARTED")
        print(f"   Press Ctrl+C to stop gracefully")
        print("=" * 80)

        start_time = time.time()

        try:
            self.hunter.run_autonomous_hunt()

            # Normal completion
            elapsed = time.time() - start_time
            print(f"\n🏁 Hunt completed normally after {elapsed/3600:.1f} hours")

        except KeyboardInterrupt:
            elapsed = time.time() - start_time
            print(f"\n👋 Hunt interrupted by user after {elapsed/3600:.1f} hours")

        except Exception as e:
            elapsed = time.time() - start_time
            print(f"\n❌ Hunt failed after {elapsed/3600:.1f} hours: {e}")
            return False

        # Final session update
        session_info['end_time'] = datetime.now().isoformat()
        session_info['elapsed_hours'] = elapsed / 3600
        session_info['final_stats'] = dict(self.hunter.stats)
        session_info['final_stats']['session_start'] = session_info['final_stats']['session_start'].isoformat()

        with open(session_dir / "session_info.json", 'w') as f:
            json.dump(session_info, f, indent=2)

        print(f"\n📁 Session complete! Check results in: {session_dir}")
        return True

    def list_sessions(self, config):
        """List recent hunt sessions"""
        output_dir = Path(config.session.output_base_dir)

        if not output_dir.exists():
            print("📭 No sessions found")
            return

        sessions = []
        for session_path in output_dir.iterdir():
            if session_path.is_dir() and session_path.name.startswith(config.session.session_name_prefix):
                info_file = session_path / "session_info.json"
                summary_file = session_path / f"{session_path.name}_summary.json"

                session_info = {
                    'name': session_path.name,
                    'path': session_path,
                    'has_info': info_file.exists(),
                    'has_summary': summary_file.exists(),
                    'created': session_path.stat().st_mtime
                }

                if info_file.exists():
                    try:
                        with open(info_file, 'r') as f:
                            info_data = json.load(f)
                            session_info.update(info_data)
                    except Exception as e:
                        session_info['info_error'] = str(e)

                sessions.append(session_info)

        # Sort by creation time, newest first
        sessions.sort(key=lambda x: x['created'], reverse=True)

        print(f"📋 Recent Hunt Sessions ({len(sessions)} found)")
        print("=" * 80)

        for session in sessions[:10]:  # Show last 10
            created = datetime.fromtimestamp(session['created'])
            print(f"\n📁 {session['name']}")
            print(f"   Created: {created.strftime('%Y-%m-%d %H:%M:%S')}")

            if 'start_time' in session:
                start_time = datetime.fromisoformat(session['start_time'])
                print(f"   Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")

            if 'elapsed_hours' in session:
                print(f"   Duration: {session['elapsed_hours']:.1f} hours")

            if 'final_stats' in session:
                stats = session['final_stats']
                print(f"   Results: {stats.get('voice_detections', 0)} voice detections, "
                      f"{stats.get('captures_saved', 0)} captures saved")

            print(f"   Path: {session['path']}")

    def show_session_details(self, session_name: str, config):
        """Show detailed information about a specific session"""
        session_path = Path(config.session.output_base_dir) / session_name

        if not session_path.exists():
            print(f"❌ Session not found: {session_name}")
            return

        info_file = session_path / "session_info.json"
        summary_file = session_path / f"{session_name}_summary.json"
        log_file = session_path / f"{session_name}.log"

        print(f"📊 Session Details: {session_name}")
        print("=" * 80)

        # Basic info
        if info_file.exists():
            with open(info_file, 'r') as f:
                info = json.load(f)

            print(f"\n📋 Session Information:")
            print(f"   Start: {info.get('start_time', 'Unknown')}")
            if 'end_time' in info:
                print(f"   End: {info['end_time']}")
            if 'elapsed_hours' in info:
                print(f"   Duration: {info['elapsed_hours']:.1f} hours")

            print(f"\n🔧 Configuration:")
            config_info = info.get('configuration', {})
            print(f"   Real RF: {config_info.get('hardware', {}).get('use_real_rf', 'Unknown')}")
            print(f"   Voice Threshold: {config_info.get('vad', {}).get('voice_threshold', 'Unknown')}")
            print(f"   Max Runtime: {config_info.get('session', {}).get('max_runtime_hours', 'Unknown')} hours")

        # Summary stats
        if summary_file.exists():
            with open(summary_file, 'r') as f:
                summary = json.load(f)

            print(f"\n📊 Final Statistics:")
            print(f"   Frequencies Scanned: {summary.get('frequencies_scanned', 0)}")
            print(f"   Voice Detections: {summary.get('voice_detections', 0)}")
            print(f"   Maritime Finds: {summary.get('maritime_finds', 0)}")
            print(f"   Aviation Finds: {summary.get('aviation_finds', 0)}")
            print(f"   Total Voice Time: {summary.get('total_voice_time', 0)/60:.1f} minutes")
            print(f"   Captures Saved: {summary.get('captures_saved', 0)}")
            print(f"   Errors: {summary.get('errors', 0)}")

            captures = summary.get('captures', [])
            if captures:
                print(f"\n🎙️  Voice Captures ({len(captures)}):")
                for capture in captures[:5]:  # Show first 5
                    freq_name = capture.get('freq_name', 'Unknown')
                    freq_type = capture.get('type', 'Unknown')
                    timestamp = capture.get('timestamp', 'Unknown')
                    print(f"   • {freq_name} ({freq_type}) - {timestamp}")

                if len(captures) > 5:
                    print(f"   ... and {len(captures) - 5} more")

        # File listing
        capture_files = list(session_path.glob("*.wav"))
        if capture_files:
            print(f"\n📁 Audio Files ({len(capture_files)}):")
            for audio_file in sorted(capture_files)[-5:]:  # Show last 5
                size_mb = audio_file.stat().st_size / (1024 * 1024)
                print(f"   • {audio_file.name} ({size_mb:.1f} MB)")

        print(f"\n📂 Full Path: {session_path}")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Autonomous RF Voice Hunter - Extended unattended scanning",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with default settings
  python scripts/run_autonomous_rf_hunt.py

  # Run in simulation mode for 2 hours
  python scripts/run_autonomous_rf_hunt.py --simulation --runtime-hours 2

  # Run with custom voice threshold
  python scripts/run_autonomous_rf_hunt.py --voice-threshold 0.15

  # Use custom configuration file
  python scripts/run_autonomous_rf_hunt.py --config-file my_config.json

  # List recent sessions
  python scripts/run_autonomous_rf_hunt.py --list-sessions

  # Show details of specific session
  python scripts/run_autonomous_rf_hunt.py --show-session rf_hunt_20231201_120000
        """
    )

    # Main action group
    action_group = parser.add_mutually_exclusive_group()
    action_group.add_argument('--list-sessions', action='store_true',
                             help='List recent hunt sessions')
    action_group.add_argument('--show-session', type=str,
                             help='Show details of specific session')

    # Hunt configuration
    parser.add_argument('--session-name', type=str,
                       help='Custom session name (default: auto-generated)')
    parser.add_argument('--config-file', type=str,
                       help='Custom configuration file path')
    parser.add_argument('--runtime-hours', type=float,
                       help='Maximum runtime in hours (default: from config)')
    parser.add_argument('--voice-threshold', type=float,
                       help='Voice detection threshold (default: from config)')
    parser.add_argument('--gain', type=int,
                       help='SDR gain in dB (default: from config)')
    parser.add_argument('--output-dir', type=str,
                       help='Output directory (default: from config)')

    # Operation modes
    parser.add_argument('--simulation', dest='use_simulation', action='store_true',
                       help='Force simulation mode (no real RF hardware)')
    parser.add_argument('--skip-preflight', action='store_true',
                       help='Skip preflight checks (not recommended)')

    args = parser.parse_args()

    launcher = AutonomousHuntLauncher()

    try:
        if args.list_sessions:
            config = load_config_from_env()
            launcher.list_sessions(config)

        elif args.show_session:
            config = load_config_from_env()
            launcher.show_session_details(args.show_session, config)

        else:
            # Run autonomous hunt
            success = launcher.run_autonomous_hunt(args)
            return 0 if success else 1

    except KeyboardInterrupt:
        print("\n👋 Interrupted by user")
        return 0
    except Exception as e:
        print(f"❌ Launcher error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())