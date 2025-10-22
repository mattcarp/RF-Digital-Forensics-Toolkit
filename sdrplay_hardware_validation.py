#!/usr/bin/env python3
"""
SDRplay Hardware Validation Script
RF Digital Forensics Toolkit - Comprehensive SDRplay RSPdx/RSPduo Hardware Testing

This script performs comprehensive validation of SDRplay hardware including:
- USB device detection and driver verification
- SDRplay API service validation
- SoapySDR integration testing
- Basic functionality and parameter testing
- Hardware capability assessment

Based on: test_sdrplay_connection.py, simple_sdrplay_test.py, kenneth_sdrplay_interface.py
"""

import json
import logging
import os
import subprocess
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

try:
    import numpy as np
    import SoapySDR

    SOAPY_AVAILABLE = True
except ImportError:
    SOAPY_AVAILABLE = False
    print("WARNING: SoapySDR not available. Some tests will be skipped.")


class SDRplayValidator:
    def __init__(self, log_level=logging.INFO):
        self.setup_logging(log_level)
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "system_info": {},
            "usb_detection": {},
            "api_validation": {},
            "soapy_integration": {},
            "basic_functionality": {},
            "overall_status": "UNKNOWN",
        }

    def setup_logging(self, log_level):
        logging.basicConfig(
            level=log_level,
            format="%(asctime)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(
                    f'sdrplay_validation_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
                ),
                logging.StreamHandler(sys.stdout),
            ],
        )
        self.logger = logging.getLogger(__name__)

    def run_command(self, cmd: List[str], timeout: int = 30) -> Tuple[bool, str, str]:
        """Execute command and return success status, stdout, stderr"""
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=timeout, check=False
            )
            return result.returncode == 0, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return False, "", f"Command timed out after {timeout}s"
        except Exception as e:
            return False, "", str(e)

    def check_system_info(self) -> Dict[str, Any]:
        """Gather system information"""
        self.logger.info("Collecting system information...")

        system_info = {
            "platform": sys.platform,
            "python_version": sys.version,
            "timestamp": datetime.now().isoformat(),
        }

        # Get macOS version
        if sys.platform == "darwin":
            success, stdout, stderr = self.run_command(["sw_vers"])
            if success:
                system_info["macos_version"] = stdout.strip()

        # Get hardware info
        success, stdout, stderr = self.run_command(
            ["system_profiler", "SPHardwareDataType"]
        )
        if success:
            system_info["hardware_overview"] = stdout

        self.results["system_info"] = system_info
        return system_info

    def check_usb_detection(self) -> Dict[str, Any]:
        """Check for SDRplay USB device detection"""
        self.logger.info("Checking USB device detection...")

        usb_results = {
            "sdrplay_detected": False,
            "device_info": [],
            "usb_devices": None,
        }

        # Check USB devices for SDRplay vendor ID (0x1df7)
        success, stdout, stderr = self.run_command(["system_profiler", "SPUSBDataType"])
        if success:
            usb_results["usb_devices"] = stdout

            # Look for SDRplay devices
            lines = stdout.split("\n")
            current_device = {}
            in_sdrplay_device = False

            for line in lines:
                line = line.strip()
                if "Vendor ID:" in line and "0x1df7" in line:
                    in_sdrplay_device = True
                    current_device = {"vendor_id": "0x1df7"}
                elif in_sdrplay_device:
                    if "Product ID:" in line:
                        current_device["product_id"] = line.split(":")[1].strip()
                    elif "Serial Number:" in line:
                        current_device["serial_number"] = line.split(":")[1].strip()
                    elif "Speed:" in line:
                        current_device["speed"] = line.split(":")[1].strip()
                    elif line.startswith("Location ID:"):
                        current_device["location"] = line.split(":")[1].strip()
                        usb_results["device_info"].append(current_device)
                        usb_results["sdrplay_detected"] = True
                        in_sdrplay_device = False
                        current_device = {}

        if not usb_results["sdrplay_detected"]:
            self.logger.warning("No SDRplay devices detected via USB")
        else:
            self.logger.info(
                f"Found {len(usb_results['device_info'])} SDRplay device(s)"
            )
            for device in usb_results["device_info"]:
                self.logger.info(f"Device: {device}")

        self.results["usb_detection"] = usb_results
        return usb_results

    def check_sdrplay_api(self) -> Dict[str, Any]:
        """Check SDRplay API installation and service"""
        self.logger.info("Checking SDRplay API installation...")

        api_results = {
            "api_installed": False,
            "service_running": False,
            "api_version": None,
            "api_path": None,
            "service_status": None,
        }

        # Check for API installation
        api_paths = [
            "/Library/SDRplayAPI/3.15.1/bin/sdrplay_apiService",
            "/usr/local/lib/libsdrplay_api.so",
            "/opt/homebrew/lib/libsdrplay_api.dylib",
        ]

        for path in api_paths:
            if os.path.exists(path):
                api_results["api_installed"] = True
                api_results["api_path"] = path
                self.logger.info(f"SDRplay API found at: {path}")
                break

        if not api_results["api_installed"]:
            self.logger.warning("SDRplay API not found in standard locations")

        # Check if API service is running
        success, stdout, stderr = self.run_command(["ps", "aux"])
        if success and "sdrplay_apiService" in stdout:
            api_results["service_running"] = True
            api_results["service_status"] = "Running"
            self.logger.info("SDRplay API service is running")
        else:
            api_results["service_running"] = False
            api_results["service_status"] = "Not running"
            self.logger.warning("SDRplay API service not detected")

        self.results["api_validation"] = api_results
        return api_results

    def check_soapy_integration(self) -> Dict[str, Any]:
        """Test SoapySDR integration with SDRplay"""
        self.logger.info("Testing SoapySDR integration...")

        soapy_results = {
            "soapysdr_available": SOAPY_AVAILABLE,
            "sdrplay_module_loaded": False,
            "devices_found": [],
            "device_probe": None,
            "soapy_util_find": None,
            "soapy_util_probe": None,
        }

        if not SOAPY_AVAILABLE:
            self.logger.warning("SoapySDR not available - skipping integration tests")
            self.results["soapy_integration"] = soapy_results
            return soapy_results

        # Test SoapySDRUtil --find
        success, stdout, stderr = self.run_command(["SoapySDRUtil", "--find"])
        if success:
            soapy_results["soapy_util_find"] = stdout
            self.logger.info("SoapySDRUtil --find successful")

            # Parse devices
            if "driver = sdrplay" in stdout:
                soapy_results["sdrplay_module_loaded"] = True
                self.logger.info("SDRplay driver detected in SoapySDR")
        else:
            self.logger.error(f"SoapySDRUtil --find failed: {stderr}")

        # Test SoapySDRUtil --probe for SDRplay
        success, stdout, stderr = self.run_command(
            ["SoapySDRUtil", "--probe=driver=sdrplay"]
        )
        if success:
            soapy_results["soapy_util_probe"] = stdout
            self.logger.info("SoapySDRUtil --probe successful")
        else:
            self.logger.warning(f"SoapySDRUtil --probe failed: {stderr}")

        # Test Python SoapySDR integration
        try:
            devices = SoapySDR.Device.enumerate()
            soapy_results["devices_found"] = devices

            for i, device in enumerate(devices):
                if device.get("driver") == "sdrplay":
                    self.logger.info(f"SDRplay device {i}: {device}")
                    soapy_results["sdrplay_module_loaded"] = True

        except Exception as e:
            self.logger.error(f"Python SoapySDR enumeration failed: {e}")

        self.results["soapy_integration"] = soapy_results
        return soapy_results

    def test_basic_functionality(self) -> Dict[str, Any]:
        """Test basic SDRplay functionality"""
        self.logger.info("Testing basic SDRplay functionality...")

        func_results = {
            "device_connection": False,
            "parameter_setting": False,
            "sample_capture": False,
            "frequency_setting": False,
            "gain_control": False,
            "sample_rate_setting": False,
            "error_messages": [],
        }

        if not SOAPY_AVAILABLE:
            func_results["error_messages"].append("SoapySDR not available")
            self.results["basic_functionality"] = func_results
            return func_results

        try:
            # Try to connect to SDRplay device
            devices = SoapySDR.Device.enumerate("driver=sdrplay")
            if not devices:
                func_results["error_messages"].append("No SDRplay devices found")
                self.results["basic_functionality"] = func_results
                return func_results

            self.logger.info(f"Found SDRplay device: {devices[0]}")

            # Connect to first device
            sdr = SoapySDR.Device(devices[0])
            func_results["device_connection"] = True
            self.logger.info("Successfully connected to SDRplay device")

            # Test frequency setting
            try:
                test_freq = 100e6  # 100 MHz
                sdr.setFrequency(SoapySDR.SOAPY_SDR_RX, 0, test_freq)
                actual_freq = sdr.getFrequency(SoapySDR.SOAPY_SDR_RX, 0)
                if abs(actual_freq - test_freq) < 1000:  # Within 1 kHz
                    func_results["frequency_setting"] = True
                    self.logger.info(
                        f"Frequency setting successful: {actual_freq/1e6:.3f} MHz"
                    )
                else:
                    func_results["error_messages"].append(
                        f"Frequency mismatch: set {test_freq/1e6:.3f}, got {actual_freq/1e6:.3f}"
                    )
            except Exception as e:
                func_results["error_messages"].append(f"Frequency setting failed: {e}")

            # Test sample rate setting
            try:
                test_rate = 2e6  # 2 MS/s
                sdr.setSampleRate(SoapySDR.SOAPY_SDR_RX, 0, test_rate)
                actual_rate = sdr.getSampleRate(SoapySDR.SOAPY_SDR_RX, 0)
                if abs(actual_rate - test_rate) < test_rate * 0.01:  # Within 1%
                    func_results["sample_rate_setting"] = True
                    self.logger.info(
                        f"Sample rate setting successful: {actual_rate/1e6:.3f} MS/s"
                    )
                else:
                    func_results["error_messages"].append(
                        f"Sample rate mismatch: set {test_rate/1e6:.3f}, got {actual_rate/1e6:.3f}"
                    )
            except Exception as e:
                func_results["error_messages"].append(
                    f"Sample rate setting failed: {e}"
                )

            # Test gain control
            try:
                gain_ranges = sdr.getGainRange(SoapySDR.SOAPY_SDR_RX, 0)
                if gain_ranges:
                    test_gain = gain_ranges[0].minimum() + 10  # Set 10dB above minimum
                    sdr.setGain(SoapySDR.SOAPY_SDR_RX, 0, test_gain)
                    actual_gain = sdr.getGain(SoapySDR.SOAPY_SDR_RX, 0)
                    func_results["gain_control"] = True
                    self.logger.info(f"Gain control successful: {actual_gain:.1f} dB")
                else:
                    func_results["error_messages"].append("No gain ranges available")
            except Exception as e:
                func_results["error_messages"].append(f"Gain control failed: {e}")

            # Test sample capture
            try:
                # Setup stream
                rx_stream = sdr.setupStream(
                    SoapySDR.SOAPY_SDR_RX, SoapySDR.SOAPY_SDR_CF32
                )
                sdr.activateStream(rx_stream)

                # Capture samples
                buff = np.zeros(1024, dtype=np.complex64)
                sr = sdr.readStream(rx_stream, [buff], len(buff), timeoutUs=1000000)

                if sr.ret > 0:
                    func_results["sample_capture"] = True
                    self.logger.info(f"Sample capture successful: {sr.ret} samples")

                    # Basic signal analysis
                    power = np.mean(np.abs(buff) ** 2)
                    self.logger.info(
                        f"Average signal power: {10*np.log10(power):.1f} dB"
                    )
                else:
                    func_results["error_messages"].append(
                        f"Sample capture failed: {sr.ret}"
                    )

                sdr.deactivateStream(rx_stream)
                sdr.closeStream(rx_stream)

            except Exception as e:
                func_results["error_messages"].append(f"Sample capture failed: {e}")

            # Test parameter retrieval
            try:
                info_keys = ["driver", "hardware", "revision"]
                device_info = {}
                for key in info_keys:
                    try:
                        device_info[key] = sdr.getHardwareInfo().get(key, "N/A")
                    except:
                        device_info[key] = "N/A"

                func_results["parameter_setting"] = True
                func_results["device_info"] = device_info
                self.logger.info(f"Device info: {device_info}")

            except Exception as e:
                func_results["error_messages"].append(
                    f"Parameter retrieval failed: {e}"
                )

        except Exception as e:
            func_results["error_messages"].append(f"Device connection failed: {e}")
            self.logger.error(f"Basic functionality test failed: {e}")

        self.results["basic_functionality"] = func_results
        return func_results

    def generate_report(self) -> str:
        """Generate comprehensive validation report"""
        self.logger.info("Generating validation report...")

        report = []
        report.append("=" * 80)
        report.append("SDRplay Hardware Validation Report")
        report.append("=" * 80)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")

        # Overall status
        usb_ok = self.results["usb_detection"]["sdrplay_detected"]
        api_ok = self.results["api_validation"]["service_running"]
        soapy_ok = self.results["soapy_integration"]["sdrplay_module_loaded"]
        func_ok = self.results["basic_functionality"]["device_connection"]

        overall_status = "PASS" if all([usb_ok, api_ok, soapy_ok, func_ok]) else "FAIL"
        self.results["overall_status"] = overall_status

        report.append(f"OVERALL STATUS: {overall_status}")
        report.append("")

        # Test results summary
        report.append("TEST RESULTS SUMMARY:")
        report.append("-" * 40)
        report.append(f"USB Detection:        {'PASS' if usb_ok else 'FAIL'}")
        report.append(f"API Service:          {'PASS' if api_ok else 'FAIL'}")
        report.append(f"SoapySDR Integration: {'PASS' if soapy_ok else 'FAIL'}")
        report.append(f"Basic Functionality:  {'PASS' if func_ok else 'FAIL'}")
        report.append("")

        # Detailed results
        if self.results["usb_detection"]["sdrplay_detected"]:
            report.append("USB DETECTION - DETAILS:")
            for device in self.results["usb_detection"]["device_info"]:
                report.append(f"  Found device: {device}")
        else:
            report.append("USB DETECTION - NO DEVICES FOUND")
        report.append("")

        if self.results["api_validation"]["service_running"]:
            report.append("API SERVICE - RUNNING")
            report.append(f"  Path: {self.results['api_validation']['api_path']}")
        else:
            report.append("API SERVICE - NOT RUNNING")
        report.append("")

        if self.results["soapy_integration"]["sdrplay_module_loaded"]:
            report.append("SOAPYSDR INTEGRATION - SUCCESS")
            report.append(
                f"  Devices found: {len(self.results['soapy_integration']['devices_found'])}"
            )
        else:
            report.append("SOAPYSDR INTEGRATION - FAILED")
        report.append("")

        # Error messages
        if self.results["basic_functionality"]["error_messages"]:
            report.append("ERROR MESSAGES:")
            for error in self.results["basic_functionality"]["error_messages"]:
                report.append(f"  - {error}")
            report.append("")

        # Troubleshooting
        if overall_status == "FAIL":
            report.append("TROUBLESHOOTING RECOMMENDATIONS:")
            report.append("-" * 40)

            if not usb_ok:
                report.append("• USB Detection Failed:")
                report.append("  - Check USB cable connection")
                report.append("  - Try different USB port")
                report.append("  - Verify SDRplay device power")
                report.append("")

            if not api_ok:
                report.append("• API Service Failed:")
                report.append("  - Install SDRplay API from www.sdrplay.com")
                report.append("  - Restart SDRplay API service:")
                report.append("    sudo killall sdrplay_apiService")
                report.append("  - Check for conflicting processes")
                report.append("")

            if not soapy_ok:
                report.append("• SoapySDR Integration Failed:")
                report.append("  - Install SoapySDR: brew install soapysdr")
                report.append("  - Install SoapySDRPlay3: brew install soapysdrplay3")
                report.append("  - Check module loading with: SoapySDRUtil --find")
                report.append("")

        # Next steps
        report.append("NEXT STEPS:")
        report.append("-" * 20)
        if overall_status == "PASS":
            report.append("✅ Hardware validation successful!")
            report.append("• Proceed to frequency range testing")
            report.append("• Run ADC validation tests")
            report.append("• Test Malta maritime frequencies")
        else:
            report.append("❌ Hardware validation failed!")
            report.append("• Fix issues identified above")
            report.append("• Re-run validation after fixes")
            report.append("• Contact support if issues persist")

        report.append("")
        report.append("=" * 80)

        return "\n".join(report)

    def save_results(self, filename: Optional[str] = None) -> str:
        """Save validation results to JSON file"""
        if filename is None:
            filename = f"sdrplay_validation_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        with open(filename, "w") as f:
            json.dump(self.results, f, indent=2)

        self.logger.info(f"Results saved to: {filename}")
        return filename

    def run_full_validation(self) -> Dict[str, Any]:
        """Run complete validation sequence"""
        self.logger.info("Starting SDRplay hardware validation...")

        try:
            # Run all validation tests
            self.check_system_info()
            self.check_usb_detection()
            self.check_sdrplay_api()
            self.check_soapy_integration()
            self.test_basic_functionality()

            # Generate and display report
            report = self.generate_report()
            print(report)

            # Save results
            results_file = self.save_results()

            self.logger.info("SDRplay hardware validation completed!")
            return self.results

        except Exception as e:
            self.logger.error(f"Validation failed with exception: {e}")
            self.results["overall_status"] = "ERROR"
            raise


def main():
    """Main validation entry point"""
    validator = SDRplayValidator()

    try:
        results = validator.run_full_validation()

        # Exit with appropriate code
        exit_code = 0 if results["overall_status"] == "PASS" else 1
        sys.exit(exit_code)

    except KeyboardInterrupt:
        print("\nValidation interrupted by user")
        sys.exit(2)
    except Exception as e:
        print(f"Validation failed: {e}")
        sys.exit(3)


if __name__ == "__main__":
    main()
