#!/usr/bin/env python3
"""
Kenneth RF Digital Forensics - Setup Verification Script
Comprehensive testing of all Kenneth OpenWebRX+ components

Mission: Catching Bad Actors | Helping Those in Distress
Location: Malta - Mediterranean Watch
Hardware: HackRF One (Serial: 0000000000000000457863c82e2a5353)

This script verifies:
- OpenWebRX+ installation and dependencies
- HackRF hardware detection and configuration
- Configuration file validity and Malta frequency profiles
- Directory structure and permissions
- Basic OpenWebRX+ functionality

Author: Kenneth Project Team
"""

import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional, Tuple

# Project paths
PROJECT_DIR = Path(__file__).parent.absolute()
OPENWEBRX_DIR = PROJECT_DIR / "openwebrx"
CONFIG_FILE = PROJECT_DIR / "config" / "openwebrx" / "config_webrx.py"
CAPTURES_DIR = PROJECT_DIR / "captures"
LOGS_DIR = PROJECT_DIR / "logs"
WATERFALL_COLORS_FILE = (
    PROJECT_DIR / "config" / "openwebrx" / "kenneth_waterfall_colors.py"
)

# Test results storage
test_results = []


class TestResult:
    """Container for individual test results"""

    def __init__(
        self, name: str, status: str, message: str, details: Optional[str] = None
    ):
        self.name = name
        self.status = status  # PASS, FAIL, WARN, SKIP
        self.message = message
        self.details = details


def print_banner():
    """Print Kenneth verification banner"""
    banner = """
🎯 ================================================================= 🎯
              KENNETH RF DIGITAL FORENSICS PLATFORM
                        Setup Verification
                 Malta - Mediterranean Watch Position
        Mission: Catching Bad Actors | Helping Those in Distress
🎯 ================================================================= 🎯
"""
    print(banner)


def run_command(
    cmd: List[str], capture_output: bool = True, timeout: int = 30
) -> Tuple[int, str, str]:
    """
    Run a system command and return results

    Args:
        cmd: Command and arguments as list
        capture_output: Whether to capture stdout/stderr
        timeout: Command timeout in seconds

    Returns:
        Tuple of (return_code, stdout, stderr)
    """
    try:
        result = subprocess.run(
            cmd, capture_output=capture_output, text=True, timeout=timeout
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"Command timeout after {timeout}s"
    except Exception as e:
        return -1, "", str(e)


def check_command_exists(command: str) -> bool:
    """Check if a command exists in PATH"""
    returncode, _, _ = run_command(["which", command])
    return returncode == 0


def test_system_dependencies():
    """Test system dependencies and tools"""
    print("\n🔍 Testing System Dependencies...")

    # Required system commands
    required_commands = {
        "python3": "Python 3 interpreter",
        "pip3": "Python package installer",
        "git": "Git version control",
        "hackrf_info": "HackRF tools",
        "SoapySDRUtil": "SoapySDR utilities",
    }

    for cmd, description in required_commands.items():
        if check_command_exists(cmd):
            if cmd == "python3":
                # Get Python version
                returncode, stdout, _ = run_command([cmd, "--version"])
                version = stdout.strip() if returncode == 0 else "Unknown"
                test_results.append(
                    TestResult(
                        f"System Command: {cmd}",
                        "PASS",
                        f"✅ {description} found",
                        f"Version: {version}",
                    )
                )
            else:
                test_results.append(
                    TestResult(
                        f"System Command: {cmd}", "PASS", f"✅ {description} found"
                    )
                )
        else:
            test_results.append(
                TestResult(
                    f"System Command: {cmd}",
                    "FAIL",
                    f"❌ {description} not found",
                    f"Install with: brew install {cmd.lower()}",
                )
            )


def test_hackrf_hardware():
    """Test HackRF hardware detection"""
    print("\n📡 Testing HackRF Hardware...")

    # Test hackrf_info
    if check_command_exists("hackrf_info"):
        returncode, stdout, stderr = run_command(["hackrf_info"])
        if returncode == 0 and "Found HackRF" in stdout:
            if "457863c82e2a5353" in stdout:
                test_results.append(
                    TestResult(
                        "HackRF Detection (hackrf_info)",
                        "PASS",
                        "✅ Target HackRF detected",
                        "Serial: 0000000000000000457863c82e2a5353",
                    )
                )
            else:
                test_results.append(
                    TestResult(
                        "HackRF Detection (hackrf_info)",
                        "WARN",
                        "⚠️  Different HackRF detected",
                        "Expected serial: 0000000000000000457863c82e2a5353",
                    )
                )
        else:
            test_results.append(
                TestResult(
                    "HackRF Detection (hackrf_info)",
                    "FAIL",
                    "❌ HackRF not detected",
                    f"Error: {stderr}",
                )
            )
    else:
        test_results.append(
            TestResult(
                "HackRF Detection (hackrf_info)", "SKIP", "⏭️  hackrf_info not available"
            )
        )

    # Test SoapySDR HackRF
    if check_command_exists("SoapySDRUtil"):
        returncode, stdout, stderr = run_command(
            ["SoapySDRUtil", "--probe=driver=hackrf"]
        )
        if returncode == 0 and "HackRF" in stdout:
            if "457863c82e2a5353" in stdout:
                test_results.append(
                    TestResult(
                        "HackRF Detection (SoapySDR)",
                        "PASS",
                        "✅ Target HackRF detected via SoapySDR",
                        "Serial: 0000000000000000457863c82e2a5353",
                    )
                )
            else:
                test_results.append(
                    TestResult(
                        "HackRF Detection (SoapySDR)",
                        "WARN",
                        "⚠️  Different HackRF detected via SoapySDR",
                        "This may still work correctly",
                    )
                )
        else:
            test_results.append(
                TestResult(
                    "HackRF Detection (SoapySDR)",
                    "FAIL",
                    "❌ HackRF not detected via SoapySDR",
                    "Check USB connection and drivers",
                )
            )


def test_openwebrx_installation():
    """Test OpenWebRX+ installation"""
    print("\n📦 Testing OpenWebRX+ Installation...")

    # Check OpenWebRX directory
    if OPENWEBRX_DIR.exists():
        test_results.append(
            TestResult(
                "OpenWebRX+ Directory",
                "PASS",
                "✅ OpenWebRX+ directory found",
                str(OPENWEBRX_DIR),
            )
        )

        # Check main OpenWebRX script
        openwebrx_py = OPENWEBRX_DIR / "openwebrx.py"
        if openwebrx_py.exists():
            test_results.append(
                TestResult("OpenWebRX+ Main Script", "PASS", "✅ openwebrx.py found")
            )
        else:
            test_results.append(
                TestResult(
                    "OpenWebRX+ Main Script",
                    "FAIL",
                    "❌ openwebrx.py not found",
                    "OpenWebRX+ installation may be incomplete",
                )
            )

        # Check requirements.txt
        requirements_txt = OPENWEBRX_DIR / "requirements.txt"
        if requirements_txt.exists():
            test_results.append(
                TestResult(
                    "OpenWebRX+ Requirements", "PASS", "✅ requirements.txt found"
                )
            )
        else:
            test_results.append(
                TestResult(
                    "OpenWebRX+ Requirements", "WARN", "⚠️  requirements.txt not found"
                )
            )

    else:
        test_results.append(
            TestResult(
                "OpenWebRX+ Installation",
                "FAIL",
                "❌ OpenWebRX+ not installed",
                "Run: ./install_openwebrx_plus.sh",
            )
        )


def test_configuration_files():
    """Test Kenneth configuration files"""
    print("\n🔧 Testing Configuration Files...")

    # Test main config file
    if CONFIG_FILE.exists():
        test_results.append(
            TestResult(
                "Main Configuration File",
                "PASS",
                "✅ config_webrx.py found",
                str(CONFIG_FILE),
            )
        )

        # Try to load and validate config
        try:
            spec = importlib.util.spec_from_file_location("config_webrx", CONFIG_FILE)
            config_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(config_module)

            # Check for receivers
            if hasattr(config_module, "receivers"):
                receivers = config_module.receivers
                if "Kenneth_Malta_HackRF" in receivers:
                    test_results.append(
                        TestResult(
                            "Malta HackRF Profile",
                            "PASS",
                            "✅ Kenneth Malta HackRF profile found",
                        )
                    )

                    # Check HackRF serial configuration
                    hackrf_config = receivers["Kenneth_Malta_HackRF"]
                    if "457863c82e2a5353" in str(hackrf_config.get("device", "")):
                        test_results.append(
                            TestResult(
                                "HackRF Serial Configuration",
                                "PASS",
                                "✅ Target HackRF serial configured",
                            )
                        )
                    else:
                        test_results.append(
                            TestResult(
                                "HackRF Serial Configuration",
                                "WARN",
                                "⚠️  Different or generic device configured",
                            )
                        )

                    # Check profiles
                    profiles = hackrf_config.get("profiles", {})
                    malta_profiles = [
                        "Marine_Emergency",
                        "Aviation_Emergency",
                        "Malta_FM",
                    ]
                    found_profiles = []
                    for profile in malta_profiles:
                        if profile in profiles:
                            found_profiles.append(profile)

                    if found_profiles:
                        test_results.append(
                            TestResult(
                                "Malta Frequency Profiles",
                                "PASS",
                                f"✅ Found {len(found_profiles)} Malta profiles",
                                f"Profiles: {', '.join(found_profiles)}",
                            )
                        )
                    else:
                        test_results.append(
                            TestResult(
                                "Malta Frequency Profiles",
                                "WARN",
                                "⚠️  No Malta frequency profiles found",
                            )
                        )
                else:
                    test_results.append(
                        TestResult(
                            "Malta HackRF Profile",
                            "FAIL",
                            "❌ Kenneth Malta HackRF profile not found",
                        )
                    )

            # Check recording settings
            if hasattr(config_module, "recording_enabled"):
                if config_module.recording_enabled:
                    test_results.append(
                        TestResult(
                            "Recording Configuration",
                            "PASS",
                            "✅ Recording enabled for forensic capture",
                        )
                    )
                else:
                    test_results.append(
                        TestResult(
                            "Recording Configuration", "WARN", "⚠️  Recording disabled"
                        )
                    )

        except Exception as e:
            test_results.append(
                TestResult(
                    "Configuration File Parsing",
                    "FAIL",
                    "❌ Failed to parse configuration",
                    str(e),
                )
            )

    else:
        test_results.append(
            TestResult(
                "Main Configuration File",
                "FAIL",
                "❌ config_webrx.py not found",
                str(CONFIG_FILE),
            )
        )

    # Test waterfall colors file
    if WATERFALL_COLORS_FILE.exists():
        test_results.append(
            TestResult(
                "Waterfall Colors File", "PASS", "✅ kenneth_waterfall_colors.py found"
            )
        )

        try:
            spec = importlib.util.spec_from_file_location(
                "kenneth_waterfall_colors", WATERFALL_COLORS_FILE
            )
            colors_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(colors_module)

            if hasattr(colors_module, "KENNETH_EMERGENCY"):
                test_results.append(
                    TestResult(
                        "Emergency Color Scheme",
                        "PASS",
                        "✅ Kenneth emergency color scheme loaded",
                    )
                )

        except Exception as e:
            test_results.append(
                TestResult(
                    "Waterfall Colors Parsing",
                    "FAIL",
                    "❌ Failed to parse waterfall colors",
                    str(e),
                )
            )
    else:
        test_results.append(
            TestResult(
                "Waterfall Colors File",
                "WARN",
                "⚠️  kenneth_waterfall_colors.py not found",
            )
        )


def test_directories_and_permissions():
    """Test directory structure and permissions"""
    print("\n📁 Testing Directories and Permissions...")

    required_dirs = {
        "captures": CAPTURES_DIR,
        "logs": LOGS_DIR,
        "config": PROJECT_DIR / "config" / "openwebrx",
    }

    for name, directory in required_dirs.items():
        if directory.exists():
            test_results.append(
                TestResult(
                    f"Directory: {name}",
                    "PASS",
                    f"✅ {name} directory exists",
                    str(directory),
                )
            )

            # Test write permissions
            try:
                test_file = directory / ".kenneth_test"
                test_file.touch()
                test_file.unlink()
                test_results.append(
                    TestResult(
                        f"Directory Permissions: {name}",
                        "PASS",
                        f"✅ {name} directory is writable",
                    )
                )
            except Exception as e:
                test_results.append(
                    TestResult(
                        f"Directory Permissions: {name}",
                        "FAIL",
                        f"❌ {name} directory not writable",
                        str(e),
                    )
                )
        else:
            test_results.append(
                TestResult(
                    f"Directory: {name}",
                    "FAIL",
                    f"❌ {name} directory missing",
                    f"Create with: mkdir -p {directory}",
                )
            )


def test_launcher_scripts():
    """Test Kenneth launcher scripts"""
    print("\n🚀 Testing Launcher Scripts...")

    scripts = {
        "start_kenneth_websdr.py": "Main Kenneth launcher",
        "start_kenneth_openwebrx.py": "OpenWebRX+ launcher",
        "install_openwebrx_plus.sh": "Installation script",
    }

    for script, description in scripts.items():
        script_path = PROJECT_DIR / script
        if script_path.exists():
            test_results.append(
                TestResult(f"Launcher: {script}", "PASS", f"✅ {description} found")
            )

            # Check if script is executable (for shell scripts)
            if script.endswith(".sh"):
                if os.access(script_path, os.X_OK):
                    test_results.append(
                        TestResult(
                            f"Script Permissions: {script}",
                            "PASS",
                            f"✅ {script} is executable",
                        )
                    )
                else:
                    test_results.append(
                        TestResult(
                            f"Script Permissions: {script}",
                            "WARN",
                            f"⚠️  {script} not executable",
                            f"Fix with: chmod +x {script_path}",
                        )
                    )

        else:
            test_results.append(
                TestResult(f"Launcher: {script}", "FAIL", f"❌ {description} not found")
            )


def test_openwebrx_demo_mode():
    """Test OpenWebRX+ in demo mode (no hardware required)"""
    print("\n🔬 Testing OpenWebRX+ Demo Mode...")

    if not OPENWEBRX_DIR.exists():
        test_results.append(
            TestResult("OpenWebRX+ Demo Test", "SKIP", "⏭️  OpenWebRX+ not installed")
        )
        return

    # Try to start OpenWebRX+ in demo mode with quick timeout
    try:
        print("   Starting OpenWebRX+ in demo mode (10 second test)...")

        # Change to OpenWebRX directory
        original_cwd = os.getcwd()
        os.chdir(OPENWEBRX_DIR)

        # Set environment variables
        env = os.environ.copy()
        env["OPENWEBRX_CONFIG"] = str(CONFIG_FILE)
        env["OPENWEBRX_PORT"] = "18073"  # Use different port for test

        # Start OpenWebRX+ in demo mode
        process = subprocess.Popen(
            [sys.executable, "openwebrx.py", "--demo"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )

        # Wait a few seconds for startup
        time.sleep(3)

        # Check if process is still running
        if process.poll() is None:
            test_results.append(
                TestResult(
                    "OpenWebRX+ Demo Startup",
                    "PASS",
                    "✅ OpenWebRX+ started successfully in demo mode",
                )
            )

            # Kill the process
            process.terminate()
            process.wait(timeout=5)

        else:
            # Process exited, check output
            stdout, stderr = process.communicate()
            if process.returncode == 0:
                test_results.append(
                    TestResult(
                        "OpenWebRX+ Demo Startup",
                        "PASS",
                        "✅ OpenWebRX+ demo mode completed successfully",
                    )
                )
            else:
                test_results.append(
                    TestResult(
                        "OpenWebRX+ Demo Startup",
                        "FAIL",
                        "❌ OpenWebRX+ demo mode failed",
                        f"Error: {stderr}",
                    )
                )

        # Restore working directory
        os.chdir(original_cwd)

    except Exception as e:
        test_results.append(
            TestResult("OpenWebRX+ Demo Test", "FAIL", "❌ Demo test failed", str(e))
        )


def print_results_summary():
    """Print comprehensive test results summary"""
    print("\n" + "=" * 80)
    print("🎯 KENNETH SETUP VERIFICATION RESULTS")
    print("=" * 80)

    # Count results by status
    pass_count = len([r for r in test_results if r.status == "PASS"])
    fail_count = len([r for r in test_results if r.status == "FAIL"])
    warn_count = len([r for r in test_results if r.status == "WARN"])
    skip_count = len([r for r in test_results if r.status == "SKIP"])

    print("\n📊 SUMMARY:")
    print(f"   ✅ PASSED: {pass_count}")
    print(f"   ❌ FAILED: {fail_count}")
    print(f"   ⚠️  WARNINGS: {warn_count}")
    print(f"   ⏭️  SKIPPED: {skip_count}")
    print(f"   📋 TOTAL TESTS: {len(test_results)}")

    # Print detailed results
    print("\n📋 DETAILED RESULTS:")
    print("-" * 80)

    for result in test_results:
        status_emoji = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️", "SKIP": "⏭️"}.get(
            result.status, "❓"
        )

        print(f"\n{status_emoji} {result.name}")
        print(f"   {result.message}")
        if result.details:
            print(f"   💬 {result.details}")

    # Overall assessment
    print("\n" + "=" * 80)
    if fail_count == 0:
        if warn_count == 0:
            print("🎉 KENNETH SETUP VERIFICATION: EXCELLENT")
            print("   All systems are go! Kenneth is ready for action.")
        else:
            print("✅ KENNETH SETUP VERIFICATION: GOOD")
            print("   Kenneth is functional with minor issues to address.")
    else:
        print("🔧 KENNETH SETUP VERIFICATION: NEEDS ATTENTION")
        print("   Please fix the failed tests before using Kenneth.")

    # Next steps
    print("\n🚀 NEXT STEPS:")
    if fail_count > 0:
        print("   1. Fix failed tests (see details above)")
        print("   2. Re-run verification: python3 verify_kenneth_setup.py")
        print("   3. Once all tests pass, start Kenneth")
    else:
        print("   1. Start Kenneth: python3 start_kenneth_websdr.py")
        print("   2. Access WebSDR: http://localhost:8073")
        print("   3. Begin Malta RF monitoring operations")

    print("\n📚 DOCUMENTATION & SUPPORT:")
    print("   • Installation Guide: ./install_openwebrx_plus.sh")
    print("   • Configuration: config/openwebrx/config_webrx.py")
    print("   • Launcher Options: python3 start_kenneth_websdr.py --help")
    print("   • OpenWebRX+ Docs: https://github.com/luarvique/openwebrx")

    print("\n" + "=" * 80)


def main():
    """Main verification function"""
    print_banner()

    print("🔍 Beginning comprehensive Kenneth setup verification...")
    print(
        "   This will test all components required for RF Digital Forensics operations."
    )

    # Run all tests
    test_system_dependencies()
    test_hackrf_hardware()
    test_openwebrx_installation()
    test_configuration_files()
    test_directories_and_permissions()
    test_launcher_scripts()
    test_openwebrx_demo_mode()

    # Print results
    print_results_summary()

    # Exit with appropriate code
    fail_count = len([r for r in test_results if r.status == "FAIL"])
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
