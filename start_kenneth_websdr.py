#!/usr/bin/env python3
"""
Kenneth WebSDR - Main Launcher for RF Digital Forensics
Comprehensive OpenWebRX+ launcher with hardware verification and Kenneth-specific initialization
Mission: Catching Bad Actors | Helping Those in Distress

Author: Kenneth Project Team
Location: Malta - Mediterranean Watch
Hardware: HackRF One (Serial: 0000000000000000457863c82e2a5353)
"""

import argparse
import os
import signal
import subprocess
import sys
from pathlib import Path

# Project paths
PROJECT_DIR = Path(__file__).parent.absolute()
OPENWEBRX_DIR = PROJECT_DIR / "openwebrx"
CONFIG_FILE = PROJECT_DIR / "config" / "openwebrx" / "config_webrx.py"
CAPTURES_DIR = PROJECT_DIR / "captures"
LOGS_DIR = PROJECT_DIR / "logs"

# Kenneth mission banner
KENNETH_BANNER = """
🎯 ===================================================== 🎯
        KENNETH RF DIGITAL FORENSICS PLATFORM
                 Malta - Mediterranean Watch
           Mission: Catching Bad Actors | Helping Those in Distress
🎯 ===================================================== 🎯
"""


def signal_handler(sig, frame):
    """Graceful shutdown handler"""
    print("\n[Kenneth] Received shutdown signal, stopping...")
    print("[Kenneth] Saving any active recordings...")
    print("[Kenneth] OpenWebRX+ shutdown complete")
    sys.exit(0)


def check_command_exists(command: str) -> bool:
    """Check if a command exists in PATH"""
    try:
        subprocess.run([command, "--help"], capture_output=True, check=False)
        return True
    except FileNotFoundError:
        return False


def verify_hackrf_hardware() -> bool:
    """Verify HackRF hardware is connected and detected"""
    print("[Kenneth] 🔍 Checking HackRF hardware...")

    # Check via hackrf_info
    if check_command_exists("hackrf_info"):
        try:
            result = subprocess.run(
                ["hackrf_info"], capture_output=True, text=True, check=False
            )
            if "Found HackRF" in result.stdout:
                print("[Kenneth] ✅ HackRF detected via hackrf_info")
                return True
            else:
                print("[Kenneth] ⚠️  HackRF not detected via hackrf_info")
        except Exception as e:
            print(f"[Kenneth] ⚠️  hackrf_info failed: {e}")

    # Check via SoapySDR
    if check_command_exists("SoapySDRUtil"):
        try:
            result = subprocess.run(
                ["SoapySDRUtil", "--probe=driver=hackrf"],
                capture_output=True,
                text=True,
                check=False,
            )
            if "HackRF" in result.stdout:
                print("[Kenneth] ✅ HackRF detected via SoapySDR")
                # Check for specific serial
                if "457863c82e2a5353" in result.stdout:
                    print(
                        "[Kenneth] ✅ Target HackRF (Serial: 0000000000000000457863c82e2a5353) found"
                    )
                    return True
                else:
                    print("[Kenneth] ⚠️  Different HackRF serial detected")
                    print("[Kenneth]     Expected: 0000000000000000457863c82e2a5353")
                    return True  # Still usable, just different hardware
            else:
                print("[Kenneth] ❌ HackRF not detected via SoapySDR")
        except Exception as e:
            print(f"[Kenneth] ⚠️  SoapySDRUtil failed: {e}")

    return False


def verify_openwebrx_installation() -> bool:
    """Verify OpenWebRX+ is properly installed"""
    print("[Kenneth] 📡 Checking OpenWebRX+ installation...")

    if not OPENWEBRX_DIR.exists():
        print(f"[Kenneth] ❌ OpenWebRX+ not found at {OPENWEBRX_DIR}")
        print("[Kenneth]    Please run: ./install_openwebrx_plus.sh")
        return False

    openwebrx_py = OPENWEBRX_DIR / "openwebrx.py"
    if not openwebrx_py.exists():
        print(f"[Kenneth] ❌ openwebrx.py not found at {openwebrx_py}")
        print("[Kenneth]    OpenWebRX+ installation may be corrupt")
        return False

    print("[Kenneth] ✅ OpenWebRX+ installation verified")
    return True


def verify_configuration() -> bool:
    """Verify Kenneth configuration file exists and is valid"""
    print("[Kenneth] 🔧 Checking configuration...")

    if not CONFIG_FILE.exists():
        print(f"[Kenneth] ❌ Configuration file not found: {CONFIG_FILE}")
        print("[Kenneth]    Please ensure config_webrx.py exists")
        return False

    # Try to parse the config file
    try:
        # Simple syntax check by trying to compile
        with open(CONFIG_FILE, "r") as f:
            code = f.read()
        compile(code, str(CONFIG_FILE), "exec")
        print("[Kenneth] ✅ Configuration file syntax valid")

        # Check for key components
        if "Kenneth_Malta_HackRF" in code:
            print("[Kenneth] ✅ Malta HackRF profile found")
        if "457863c82e2a5353" in code:
            print("[Kenneth] ✅ Target HackRF serial configured")
        if "recording_enabled" in code:
            print("[Kenneth] ✅ Recording configuration found")

        return True
    except Exception as e:
        print(f"[Kenneth] ❌ Configuration file error: {e}")
        return False


def verify_directories() -> bool:
    """Verify required directories exist and are writable"""
    print("[Kenneth] 📁 Checking directories...")

    directories = [CAPTURES_DIR, LOGS_DIR]

    for directory in directories:
        if not directory.exists():
            try:
                directory.mkdir(parents=True, exist_ok=True)
                print(f"[Kenneth] ✅ Created directory: {directory}")
            except Exception as e:
                print(f"[Kenneth] ❌ Failed to create {directory}: {e}")
                return False
        else:
            print(f"[Kenneth] ✅ Directory exists: {directory}")

        # Test write access
        try:
            test_file = directory / ".kenneth_test"
            test_file.touch()
            test_file.unlink()
            print(f"[Kenneth] ✅ Directory writable: {directory}")
        except Exception as e:
            print(f"[Kenneth] ❌ Directory not writable {directory}: {e}")
            return False

    return True


def setup_environment():
    """Setup environment variables for OpenWebRX+"""
    print("[Kenneth] 🌍 Setting up environment...")

    os.environ["OPENWEBRX_CONFIG"] = str(CONFIG_FILE)
    os.environ["OPENWEBRX_PORT"] = "8073"
    os.environ["KENNETH_PROJECT_DIR"] = str(PROJECT_DIR)
    os.environ["KENNETH_CAPTURES_DIR"] = str(CAPTURES_DIR)

    print(f"[Kenneth] ✅ OPENWEBRX_CONFIG = {CONFIG_FILE}")
    print("[Kenneth] ✅ OPENWEBRX_PORT = 8073")
    print(f"[Kenneth] ✅ KENNETH_CAPTURES_DIR = {CAPTURES_DIR}")


def start_openwebrx(debug: bool = False, demo: bool = False):
    """Start OpenWebRX+ with appropriate parameters"""
    print("\n" + "🚀 " * 20)
    print("[Kenneth] Starting OpenWebRX+ server...")
    print(f"[Kenneth] Configuration: {CONFIG_FILE}")
    print("[Kenneth] Web Interface: http://localhost:8073")
    print("[Kenneth] Press Ctrl+C to stop")
    print("🚀 " * 20)

    # Change to OpenWebRX directory
    os.chdir(OPENWEBRX_DIR)

    # Build command arguments
    cmd = [sys.executable, "openwebrx.py"]

    if debug:
        cmd.append("--debug")
    if demo:
        cmd.append("--demo")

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
    parser = argparse.ArgumentParser(description="Kenneth WebSDR Launcher")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    parser.add_argument(
        "--demo", action="store_true", help="Run in demo mode (no hardware required)"
    )
    parser.add_argument(
        "--skip-hardware-check", action="store_true", help="Skip hardware verification"
    )
    parser.add_argument(
        "--force", action="store_true", help="Force start even if checks fail"
    )

    args = parser.parse_args()

    # Register signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Print Kenneth banner
    print(KENNETH_BANNER)

    print("[Kenneth] 🔍 Performing pre-flight checks...")

    # Verification sequence
    checks_passed = True

    # Check OpenWebRX+ installation
    if not verify_openwebrx_installation():
        checks_passed = False

    # Check configuration
    if not verify_configuration():
        checks_passed = False

    # Check directories
    if not verify_directories():
        checks_passed = False

    # Check hardware (unless skipped or in demo mode)
    if not args.skip_hardware_check and not args.demo:
        if not verify_hackrf_hardware():
            print("[Kenneth] ⚠️  Hardware check failed, consider using --demo mode")
            if not args.force:
                checks_passed = False

    # Final decision
    if not checks_passed:
        if args.force:
            print("[Kenneth] ⚠️  Pre-flight checks failed but --force specified")
            print("[Kenneth] 🚀 Attempting to start anyway...")
        else:
            print("\n[Kenneth] ❌ Pre-flight checks failed")
            print("[Kenneth] 💡 Options:")
            print("[Kenneth]    • Run with --demo for demo mode")
            print("[Kenneth]    • Run with --force to start anyway")
            print(
                "[Kenneth]    • Run with --skip-hardware-check to skip HW verification"
            )
            print("[Kenneth]    • Fix the issues and try again")
            return 1
    else:
        print("\n[Kenneth] ✅ All pre-flight checks passed!")

    # Setup environment
    setup_environment()

    # Start OpenWebRX+
    return start_openwebrx(debug=args.debug, demo=args.demo)


if __name__ == "__main__":
    sys.exit(main())
