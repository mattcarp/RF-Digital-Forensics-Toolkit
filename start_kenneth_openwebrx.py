#!/usr/bin/env python3
"""
Kenneth OpenWebRX+ Launcher
Starts OpenWebRX+ with Kenneth-specific configuration for RF Forensics
Mission: Catching Bad Actors | Helping Those in Distress
Location: Malta - Mediterranean Watch
Hardware: HackRF One (Serial: 0000000000000000457863c82e2a5353)

Enhanced with comprehensive preflight checks and error handling.
"""

import os
import sys
import subprocess
import signal
import argparse
from pathlib import Path
from typing import Tuple

PROJECT_DIR = Path(__file__).parent.absolute()
OPENWEBRX_DIR = PROJECT_DIR / "openwebrx"
CONFIG_FILE = PROJECT_DIR / "config" / "openwebrx" / "config_webrx.py"
CAPTURES_DIR = PROJECT_DIR / "captures"
EXPECTED_HACKRF_SERIAL = "0000000000000000457863c82e2a5353"

def signal_handler(sig, frame):
    """Handle shutdown signals gracefully."""
    print("\n[Kenneth] Shutting down OpenWebRX+ gracefully...")
    sys.exit(0)

def run_command(cmd: list, timeout: int = 30) -> Tuple[int, str, str]:
    """Run command with timeout and return code, stdout, stderr."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"Command timed out after {timeout}s"
    except FileNotFoundError:
        return -1, "", f"Command not found: {cmd[0]}"

def check_command_exists(command: str) -> bool:
    """Check if a command exists in PATH"""
    try:
        subprocess.run([command, "--version"],
                      capture_output=True, check=False, timeout=10)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False

def verify_hackrf_hardware() -> bool:
    """Comprehensive HackRF hardware verification with SoapySDR probe"""
    print("[Kenneth] 🔍 Checking HackRF hardware...")

    # Check SoapySDRUtil availability
    if not check_command_exists("SoapySDRUtil"):
        print("[Kenneth] ❌ SoapySDRUtil not found")
        print("[Kenneth]    Install with: brew install soapysdr")
        return False

    # Probe HackRF via SoapySDR
    retcode, stdout, stderr = run_command(["SoapySDRUtil", "--probe=driver=hackrf"])

    if retcode != 0:
        print(f"[Kenneth] ❌ SoapySDR probe failed: {stderr}")
        return False

    if "HackRF" not in stdout:
        print("[Kenneth] ❌ HackRF not detected by SoapySDR")
        print("[Kenneth]    Troubleshooting:")
        print("[Kenneth]    1. Check USB connection")
        print("[Kenneth]    2. Try different USB port")
        print("[Kenneth]    3. Run: sudo hackrf_info")
        return False

    print("[Kenneth] ✅ HackRF detected by SoapySDR")

    # Check for specific serial number
    if EXPECTED_HACKRF_SERIAL in stdout:
        print(f"[Kenneth] ✅ Target HackRF serial confirmed: {EXPECTED_HACKRF_SERIAL}")
    else:
        print(f"[Kenneth] ⚠️  Different HackRF serial detected")
        print(f"[Kenneth]     Expected: {EXPECTED_HACKRF_SERIAL}")
        print("[Kenneth]     This may still work, but verify your hardware")

    return True

def verify_openwebrx_installation() -> bool:
    """Verify OpenWebRX+ installation exists and is complete"""
    print("[Kenneth] 📡 Checking OpenWebRX+ installation...")

    if not OPENWEBRX_DIR.exists():
        print(f"[Kenneth] ❌ OpenWebRX+ not found at {OPENWEBRX_DIR}")
        print("[Kenneth]    Run: ./install_openwebrx_plus.sh")
        return False

    # Check for main script
    openwebrx_py = OPENWEBRX_DIR / "openwebrx.py"
    if not openwebrx_py.exists():
        print(f"[Kenneth] ❌ openwebrx.py not found at {openwebrx_py}")
        print("[Kenneth]    OpenWebRX+ installation may be corrupt")
        return False

    # Check for requirements.txt
    requirements_txt = OPENWEBRX_DIR / "requirements.txt"
    if not requirements_txt.exists():
        print(f"[Kenneth] ⚠️  requirements.txt not found in {OPENWEBRX_DIR}")
    else:
        print("[Kenneth] ✅ OpenWebRX+ requirements.txt found")

    print("[Kenneth] ✅ OpenWebRX+ installation verified")
    return True

def verify_configuration() -> bool:
    """Verify Kenneth configuration file exists and contains required profiles"""
    print("[Kenneth] 🔧 Checking configuration...")

    if not CONFIG_FILE.exists():
        print(f"[Kenneth] ❌ Configuration file not found: {CONFIG_FILE}")
        print("[Kenneth]    Please ensure configuration exists!")
        print("[Kenneth]    Run: ./install_openwebrx_plus.sh")
        return False

    # Check configuration content
    try:
        with open(CONFIG_FILE, 'r') as f:
            config_content = f.read()

        # Syntax check
        compile(config_content, str(CONFIG_FILE), 'exec')
        print("[Kenneth] ✅ Configuration file syntax valid")

        # Check for required Malta profiles
        required_profiles = [
            "Marine_Emergency",
            "Aviation_Emergency",
            "Malta_FM",
            "Wide_Scan"
        ]

        missing_profiles = []
        for profile in required_profiles:
            if profile not in config_content:
                missing_profiles.append(profile)

        if missing_profiles:
            print(f"[Kenneth] ❌ Missing required Malta profiles: {missing_profiles}")
            return False

        print("[Kenneth] ✅ All required Malta profiles found")

        # Check for HackRF configuration
        if "Kenneth_Malta_HackRF" in config_content:
            print("[Kenneth] ✅ Malta HackRF profile found")

        if EXPECTED_HACKRF_SERIAL in config_content:
            print("[Kenneth] ✅ Target HackRF serial configured")

        if "recording_enabled" in config_content:
            print("[Kenneth] ✅ Recording configuration found")

        return True

    except Exception as e:
        print(f"[Kenneth] ❌ Configuration file error: {e}")
        return False

def verify_captures_directory() -> bool:
    """Ensure captures directory exists and is writable"""
    print("[Kenneth] 📁 Checking captures directory...")

    try:
        CAPTURES_DIR.mkdir(parents=True, exist_ok=True)

        # Test write permissions
        test_file = CAPTURES_DIR / ".kenneth_test"
        test_file.touch()
        test_file.unlink()

        print(f"[Kenneth] ✅ Captures directory ready: {CAPTURES_DIR}")
        return True

    except Exception as e:
        print(f"[Kenneth] ❌ Captures directory error: {e}")
        return False

def run_preflight_checks(args) -> bool:
    """Run comprehensive preflight checks"""
    print("[Kenneth] 🔍 Performing pre-flight checks...")

    checks = [
        ("OpenWebRX+ Installation", verify_openwebrx_installation),
        ("Configuration", verify_configuration),
        ("Captures Directory", verify_captures_directory)
    ]

    # Add hardware check unless skipped or in demo mode
    if not args.skip_hardware_check and not args.demo:
        checks.insert(0, ("HackRF Hardware", verify_hackrf_hardware))

    failed_checks = []

    for check_name, check_func in checks:
        try:
            if not check_func():
                failed_checks.append(check_name)
        except Exception as e:
            print(f"[Kenneth] ❌ {check_name} failed with exception: {e}")
            failed_checks.append(check_name)

    if failed_checks:
        print(f"\n[Kenneth] ❌ Failed checks: {', '.join(failed_checks)}")
        print("[Kenneth] 💡 Options:")
        print("[Kenneth]    • Run with --demo for demo mode")
        print("[Kenneth]    • Run with --skip-hardware-check to skip HW verification")
        print("[Kenneth]    • Run: python3 verify_kenneth_setup.py")
        print("[Kenneth]    • Fix the issues and try again")
        return False

    print("\n[Kenneth] ✅ All pre-flight checks passed!")
    return True

def setup_environment():
    """Setup environment variables for OpenWebRX+"""
    print("[Kenneth] 🌍 Setting up environment...")

    os.environ['OPENWEBRX_CONFIG'] = str(CONFIG_FILE)
    os.environ['OPENWEBRX_PORT'] = '8073'
    os.environ['KENNETH_PROJECT_DIR'] = str(PROJECT_DIR)
    os.environ['KENNETH_CAPTURES_DIR'] = str(CAPTURES_DIR)

    print(f"[Kenneth] ✅ OPENWEBRX_CONFIG = {CONFIG_FILE}")

def start_openwebrx(args):
    """Start OpenWebRX+ with appropriate configuration"""
    print("\n" + "🚀 " * 20)
    print("[Kenneth] Starting OpenWebRX+ server...")
    print(f"[Kenneth] Configuration: {CONFIG_FILE}")
    print("[Kenneth] Web Interface: http://localhost:8073")
    print("[Kenneth] Press Ctrl+C to stop")
    print("🚀 " * 20 + "\n")

    # Change to OpenWebRX directory
    os.chdir(OPENWEBRX_DIR)

    # Build command arguments
    cmd = [sys.executable, "openwebrx.py"]

    # Add config via command line argument if supported
    cmd.extend(["--config", str(CONFIG_FILE)])

    if args.debug:
        cmd.append("--debug")
        print("[Kenneth] 🐛 Debug mode enabled")

    if args.demo:
        cmd.append("--demo")
        print("[Kenneth] 🎭 Demo mode enabled")

    if args.max_rate:
        # Set environment variable to override Wide_Scan sample rate to 20MHz
        os.environ['KENNETH_MAX_SAMPLE_RATE'] = '20000000'
        print("[Kenneth] ⚡ Maximum sample rate enabled (20MHz)")
        print("[Kenneth]    WARNING: May cause USB bandwidth issues")

    print(f"[Kenneth] Command: {' '.join(cmd)}")

    try:
        # Start OpenWebRX+
        process = subprocess.run(cmd)
        return process.returncode
    except KeyboardInterrupt:
        print("\n[Kenneth] 🛑 OpenWebRX+ stopped by user")
        return 0
    except Exception as e:
        print(f"[Kenneth] ❌ Error starting OpenWebRX+: {e}")
        return 1

def main():
    """Main launcher function"""
    parser = argparse.ArgumentParser(
        description='Kenneth OpenWebRX+ Launcher',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 start_kenneth_openwebrx.py                   # Normal operation
  python3 start_kenneth_openwebrx.py --debug           # Debug mode
  python3 start_kenneth_openwebrx.py --demo            # Demo mode
  python3 start_kenneth_openwebrx.py --skip-hardware-check  # Skip HW checks

Mission: Catching Bad Actors | Helping Those in Distress
Location: Malta - Mediterranean Watch
Hardware: HackRF One (Serial: 0000000000000000457863c82e2a5353)
        """
    )

    parser.add_argument('--debug', action='store_true',
                       help='Enable debug mode with verbose logging')
    parser.add_argument('--prod', action='store_true',
                       help='Production mode (reserved for future use)')
    parser.add_argument('--demo', action='store_true',
                       help='Run in demo mode (no hardware required)')
    parser.add_argument('--skip-hardware-check', action='store_true',
                       help='Skip hardware verification')
    parser.add_argument('--max-rate', action='store_true',
                       help='Use maximum HackRF sample rate (20MHz) - may cause USB issues')

    args = parser.parse_args()

    # Register signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Print Kenneth banner
    print("=" * 60)
    print("🎯 KENNETH RF FORENSICS - OpenWebRX+ Launcher")
    print("Mission: 1. Catch Bad Actors | 2. Help Those in Distress")
    print("Location: Malta - Mediterranean Watch")
    print(f"Hardware: HackRF One (Serial: {EXPECTED_HACKRF_SERIAL})")
    print("=" * 60)

    # Run preflight checks
    if not run_preflight_checks(args):
        return 1

    # Setup environment
    setup_environment()

    # Start OpenWebRX+
    return start_openwebrx(args)

if __name__ == "__main__":
    sys.exit(main())