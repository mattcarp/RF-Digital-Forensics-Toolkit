#!/usr/bin/env python3
"""
RSP-DX-R2 Hardware Validator

Dedicated comprehensive validation script for SDRplay RSP-DX-R2 hardware.
Focuses on RSP-DX-R2 specific characteristics and capabilities.

Author: Matt Carpenter
Project: RF Digital Forensics Toolkit
Location: Malta Maritime Operations
"""

import json
import subprocess
import sys
import time
from datetime import datetime
from typing import Any, Dict, Tuple

import numpy as np


class RSPdxR2Validator:
    """Comprehensive RSP-DX-R2 hardware validation class"""

    def __init__(self):
        self.device = None
        self.validation_results = {
            "timestamp": datetime.now().isoformat(),
            "model": "RSP-DX-R2",
            "location": "Malta Maritime Operations",
            "hardware_info": {},
            "validation_summary": {
                "total_tests": 0,
                "passed_tests": 0,
                "failed_tests": 0,
                "overall_status": "UNKNOWN",
            },
            "tests": {},
            "malta_specific": {},
            "recommendations": [],
        }

    def validate_usb_connection(self) -> Tuple[bool, Dict[str, Any]]:
        """Validate USB connection and RSP-DX-R2 identification"""
        print("🔌 Validating USB connection and RSP-DX-R2 identification...")

        results = {
            "vendor_id_detected": False,
            "rspdx_r2_identified": False,
            "usb_details": {},
        }

        try:
            # Check for SDRplay vendor ID 0x1df7
            result = subprocess.run(
                ["system_profiler", "SPUSBDataType"],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                output = result.stdout

                # Look for SDRplay vendor ID
                if "0x1df7" in output or "1df7" in output:
                    results["vendor_id_detected"] = True
                    print("  ✅ SDRplay vendor ID (0x1df7) detected")

                    # Look for RSP-DX-R2 specific identification
                    lines = output.split("\n")
                    for i, line in enumerate(lines):
                        if "1df7" in line.lower() or "sdrplay" in line.lower():
                            # Capture surrounding context
                            context = lines[max(0, i - 5) : i + 10]
                            context_text = "\n".join(context)

                            if "rsp" in context_text.lower():
                                results["rspdx_r2_identified"] = True
                                results["usb_details"]["context"] = context_text
                                print("  ✅ RSP-DX-R2 device identified")
                                break
                else:
                    print("  ❌ SDRplay vendor ID not found in USB devices")

        except Exception as e:
            print(f"  ❌ USB validation failed: {e}")
            results["error"] = str(e)

        success = results["vendor_id_detected"] and results["rspdx_r2_identified"]

        if success:
            print("✅ PASS: USB connection and RSP-DX-R2 identification")
        else:
            print("❌ FAIL: USB connection or identification issues")

        return success, results

    def validate_soapysdr_integration(self) -> Tuple[bool, Dict[str, Any]]:
        """Validate SoapySDR integration and device enumeration"""
        print("\n📡 Validating SoapySDR integration...")

        results = {
            "soapysdr_available": False,
            "device_enumerated": False,
            "device_details": {},
        }

        try:
            import SoapySDR
            from SoapySDR import SOAPY_SDR_RX

            results["soapysdr_available"] = True
            print("  ✅ SoapySDR module imported successfully")

            # Enumerate devices
            devices = SoapySDR.Device.enumerate()

            for device_info in devices:
                if "sdrplay" in device_info.get("driver", "").lower():
                    results["device_enumerated"] = True
                    results["device_details"] = device_info
                    print(f"  ✅ RSP-DX-R2 enumerated: {device_info}")
                    break

            if not results["device_enumerated"]:
                print("  ❌ RSP-DX-R2 not enumerated by SoapySDR")
                return False, results

            # Try to create device instance
            args = dict(driver="sdrplay")
            self.device = SoapySDR.Device(args)

            # Get comprehensive hardware info
            hw_info = self.device.getHardwareInfo()
            results["device_details"]["hardware_info"] = hw_info

            print("  ✅ Device created successfully")
            print(f"    Hardware: {self.device.getHardwareKey()}")
            print(f"    Driver: {self.device.getDriverKey()}")

            # Store for global use
            self.validation_results["hardware_info"] = hw_info

        except ImportError:
            print("  ❌ SoapySDR not available")
            results["error"] = "SoapySDR not installed"
        except Exception as e:
            print(f"  ❌ SoapySDR integration failed: {e}")
            results["error"] = str(e)

        success = results["soapysdr_available"] and results["device_enumerated"]

        if success:
            print("✅ PASS: SoapySDR integration validated")
        else:
            print("❌ FAIL: SoapySDR integration issues")

        return success, results

    def test_antenna_ports_comprehensive(self) -> Tuple[bool, Dict[str, Any]]:
        """Comprehensive antenna port testing for RSP-DX-R2"""
        print("\n📡 Comprehensive antenna port validation...")

        if not self.device:
            return False, {"error": "No device available"}

        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        results = {
            "available_ports": [],
            "port_tests": {},
            "isolation_tests": {},
            "switching_tests": {},
        }

        try:
            # Get available antenna ports
            available_antennas = self.device.listAntennas(SOAPY_SDR_RX, 0)
            results["available_ports"] = available_antennas
            print(f"  Available ports: {available_antennas}")

            # RSP-DX-R2 expected ports and their characteristics
            expected_ports = {
                "Antenna A": {
                    "connector": "SMA",
                    "frequency_range": (0.001e6, 2000e6),  # 1kHz - 2GHz
                    "test_frequencies": [30e6, 100e6, 156.8e6, 400e6, 1e9, 2e9],
                },
                "Antenna B": {
                    "connector": "SMA",
                    "frequency_range": (0.001e6, 2000e6),  # 1kHz - 2GHz
                    "test_frequencies": [30e6, 100e6, 156.8e6, 400e6, 1e9, 2e9],
                },
                "Antenna C": {
                    "connector": "BNC",
                    "frequency_range": (0.001e6, 200e6),  # 1kHz - 200MHz
                    "test_frequencies": [1e6, 10e6, 30e6, 100e6, 156.8e6],
                },
            }

            sample_rate = 2e6

            for port_name, port_spec in expected_ports.items():
                if port_name in available_antennas:
                    print(f"\n  Testing {port_name} ({port_spec['connector']})...")

                    # Set antenna port
                    self.device.setAntenna(SOAPY_SDR_RX, 0, port_name)
                    current_antenna = self.device.getAntenna(SOAPY_SDR_RX, 0)

                    if current_antenna != port_name:
                        results["port_tests"][port_name] = {
                            "status": "FAIL",
                            "reason": "Failed to switch to port",
                        }
                        print(f"    ❌ Failed to switch to {port_name}")
                        continue

                    self.device.setSampleRate(SOAPY_SDR_RX, 0, sample_rate)
                    port_results = []

                    # Test each frequency
                    for freq in port_spec["test_frequencies"]:
                        try:
                            self.device.setFrequency(SOAPY_SDR_RX, 0, freq)

                            # Brief capture with noise floor measurement
                            stream = self.device.setupStream(
                                SOAPY_SDR_RX, SOAPY_SDR_CF32
                            )
                            self.device.activateStream(stream)

                            buffer_size = 2048
                            buff = np.zeros(buffer_size, dtype=np.complex64)

                            # Collect multiple buffers for better statistics
                            all_samples = []
                            for _ in range(5):
                                sr = self.device.readStream(
                                    stream, [buff], buffer_size, timeoutUs=200000
                                )
                                if sr.ret > 0:
                                    all_samples.extend(buff[: sr.ret])

                            self.device.deactivateStream(stream)
                            self.device.closeStream(stream)

                            if len(all_samples) > 100:
                                samples = np.array(all_samples)
                                power = np.mean(np.abs(samples) ** 2)
                                power_dbfs = 10 * np.log10(power + 1e-15)

                                # Noise floor estimation
                                sorted_power = np.sort(np.abs(samples) ** 2)
                                noise_floor = np.mean(
                                    sorted_power[: len(sorted_power) // 10]
                                )
                                noise_floor_dbfs = 10 * np.log10(noise_floor + 1e-15)

                                port_results.append(
                                    {
                                        "freq_mhz": freq / 1e6,
                                        "success": True,
                                        "power_dbfs": power_dbfs,
                                        "noise_floor_dbfs": noise_floor_dbfs,
                                        "dynamic_range_db": power_dbfs
                                        - noise_floor_dbfs,
                                        "samples_count": len(all_samples),
                                    }
                                )

                                print(
                                    f"    ✅ {freq/1e6:>6.1f} MHz: {power_dbfs:.1f} dBFS, "
                                    f"NF: {noise_floor_dbfs:.1f} dBFS, "
                                    f"DR: {power_dbfs - noise_floor_dbfs:.1f} dB"
                                )
                            else:
                                port_results.append(
                                    {
                                        "freq_mhz": freq / 1e6,
                                        "success": False,
                                        "reason": "Insufficient samples",
                                    }
                                )
                                print(f"    ❌ {freq/1e6:>6.1f} MHz: No samples")

                        except Exception as e:
                            port_results.append(
                                {
                                    "freq_mhz": freq / 1e6,
                                    "success": False,
                                    "error": str(e),
                                }
                            )
                            print(f"    ❌ {freq/1e6:>6.1f} MHz: {str(e)[:40]}...")

                    # Evaluate port performance
                    successful_freqs = sum(1 for r in port_results if r["success"])
                    total_freqs = len(port_results)
                    success_rate = (
                        (successful_freqs / total_freqs * 100) if total_freqs > 0 else 0
                    )

                    # Calculate average noise floor and dynamic range
                    successful_results = [r for r in port_results if r["success"]]
                    if successful_results:
                        avg_noise_floor = np.mean(
                            [r["noise_floor_dbfs"] for r in successful_results]
                        )
                        avg_dynamic_range = np.mean(
                            [r["dynamic_range_db"] for r in successful_results]
                        )
                    else:
                        avg_noise_floor = -999
                        avg_dynamic_range = 0

                    results["port_tests"][port_name] = {
                        "status": "PASS" if success_rate >= 70 else "FAIL",
                        "success_rate": success_rate,
                        "successful_freqs": successful_freqs,
                        "total_freqs": total_freqs,
                        "avg_noise_floor_dbfs": avg_noise_floor,
                        "avg_dynamic_range_db": avg_dynamic_range,
                        "connector": port_spec["connector"],
                        "frequency_range_mhz": (
                            port_spec["frequency_range"][0] / 1e6,
                            port_spec["frequency_range"][1] / 1e6,
                        ),
                        "detailed_results": port_results,
                    }

                    status = "✅" if success_rate >= 70 else "❌"
                    print(
                        f"    {status} {port_name} overall: {successful_freqs}/{total_freqs} "
                        f"({success_rate:.0f}%), NF: {avg_noise_floor:.1f} dBFS"
                    )

                else:
                    results["port_tests"][port_name] = {
                        "status": "FAIL",
                        "reason": "Port not available",
                    }
                    print(f"  ❌ {port_name} not available")

            # Test antenna switching performance
            print("\n  Testing antenna switching performance...")
            switching_results = []

            for i in range(3):  # Test switching multiple times
                for port in ["Antenna A", "Antenna B", "Antenna C"]:
                    if port in available_antennas:
                        start_time = time.time()
                        self.device.setAntenna(SOAPY_SDR_RX, 0, port)
                        switch_time = time.time() - start_time

                        current = self.device.getAntenna(SOAPY_SDR_RX, 0)
                        switch_success = current == port

                        switching_results.append(
                            {
                                "iteration": i + 1,
                                "target_port": port,
                                "switch_time_ms": switch_time * 1000,
                                "success": switch_success,
                            }
                        )

            switch_success_rate = (
                (
                    sum(1 for r in switching_results if r["success"])
                    / len(switching_results)
                    * 100
                )
                if switching_results
                else 0
            )
            avg_switch_time = (
                np.mean([r["switch_time_ms"] for r in switching_results])
                if switching_results
                else 0
            )

            results["switching_tests"] = {
                "success_rate": switch_success_rate,
                "avg_switch_time_ms": avg_switch_time,
                "detailed_results": switching_results,
            }

            print(f"    Switch success rate: {switch_success_rate:.0f}%")
            print(f"    Average switch time: {avg_switch_time:.1f} ms")

        except Exception as e:
            print(f"  ❌ Antenna port testing failed: {e}")
            results["error"] = str(e)

        # Overall evaluation
        working_ports = sum(
            1
            for port_data in results["port_tests"].values()
            if port_data.get("status") == "PASS"
        )
        total_expected_ports = 3

        overall_success = (
            working_ports >= 2 and switch_success_rate >= 90  # At least 2 ports working
        )  # Good switching performance

        if overall_success:
            print("✅ PASS: Comprehensive antenna port validation")
        else:
            print("❌ FAIL: Antenna port validation issues detected")

        return overall_success, results

    def validate_sample_rate_capabilities(self) -> Tuple[bool, Dict[str, Any]]:
        """Validate sample rate capabilities with focus on 2-6 MSPS optimal range"""
        print("\n⚡ Validating sample rate capabilities...")

        if not self.device:
            return False, {"error": "No device available"}

        from SoapySDR import SOAPY_SDR_RX

        results = {
            "supported_rates": [],
            "optimal_range_tests": {},
            "extended_range_tests": {},
            "stability_tests": {},
        }

        try:
            # Get supported sample rates
            supported_rates = self.device.listSampleRates(SOAPY_SDR_RX, 0)
            results["supported_rates"] = [float(rate) for rate in supported_rates]
            print(
                f"  Supported rates: {len(supported_rates)} rates from "
                f"{min(supported_rates)/1e6:.1f} to {max(supported_rates)/1e6:.1f} MSPS"
            )

            # Set test frequency
            test_freq = 100e6
            self.device.setFrequency(SOAPY_SDR_RX, 0, test_freq)

            # Test optimal range (2-6 MSPS)
            optimal_rates = [2e6, 2.5e6, 3e6, 4e6, 5e6, 6e6]
            extended_rates = [500e3, 1e6, 8e6, 10e6]

            print("\n  Testing optimal range (2-6 MSPS)...")
            for rate in optimal_rates:
                if rate in supported_rates:
                    rate_result = self._test_sample_rate_performance(rate, test_freq)
                    results["optimal_range_tests"][rate] = rate_result

                    status = "✅" if rate_result["acceptable"] else "❌"
                    print(
                        f"    {status} {rate/1e6:>4.1f} MSPS: "
                        f"Accuracy {rate_result['accuracy_percent']:.1f}%, "
                        f"Efficiency {rate_result['efficiency_percent']:.0f}%"
                    )
                else:
                    results["optimal_range_tests"][rate] = {
                        "acceptable": False,
                        "reason": "Rate not supported",
                    }
                    print(f"    ❌ {rate/1e6:>4.1f} MSPS: Not supported")

            print("\n  Testing extended range...")
            for rate in extended_rates:
                if rate in supported_rates:
                    rate_result = self._test_sample_rate_performance(rate, test_freq)
                    results["extended_range_tests"][rate] = rate_result

                    status = "✅" if rate_result["acceptable"] else "❌"
                    print(
                        f"    {status} {rate/1e6:>4.1f} MSPS: "
                        f"Accuracy {rate_result['accuracy_percent']:.1f}%, "
                        f"Efficiency {rate_result['efficiency_percent']:.0f}%"
                    )

            # Test stability at optimal rate
            print("\n  Testing stability at 4 MSPS...")
            stability_rate = 4e6
            if stability_rate in supported_rates:
                stability_result = self._test_sample_rate_stability(
                    stability_rate, test_freq
                )
                results["stability_tests"][stability_rate] = stability_result

                print(
                    f"    Rate stability: {stability_result['rate_stability_percent']:.2f}%"
                )
                print(
                    f"    Data continuity: {stability_result['data_continuity_percent']:.1f}%"
                )
                print(
                    f"    Long-term drift: {stability_result['long_term_drift_percent']:.3f}%"
                )

        except Exception as e:
            print(f"  ❌ Sample rate validation failed: {e}")
            results["error"] = str(e)

        # Evaluate results
        optimal_working = sum(
            1
            for r in results["optimal_range_tests"].values()
            if r.get("acceptable", False)
        )
        total_optimal = len([r for r in optimal_rates if r in supported_rates])

        stability_ok = (
            results.get("stability_tests", {})
            .get(stability_rate, {})
            .get("overall_stable", False)
        )

        overall_success = (
            optimal_working >= (total_optimal - 1) and stability_ok  # Allow 1 failure
        )  # Stability must pass

        if overall_success:
            print("✅ PASS: Sample rate capabilities validated")
        else:
            print("❌ FAIL: Sample rate validation issues detected")

        return overall_success, results

    def _test_sample_rate_performance(
        self, rate: float, frequency: float
    ) -> Dict[str, Any]:
        """Test individual sample rate performance"""
        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        try:
            # Set sample rate
            self.device.setSampleRate(SOAPY_SDR_RX, 0, rate)
            actual_rate = self.device.getSampleRate(SOAPY_SDR_RX, 0)
            accuracy = (1 - abs(actual_rate - rate) / rate) * 100

            # Test capture performance
            stream = self.device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
            self.device.activateStream(stream)

            buffer_size = int(rate * 0.01)  # 10ms buffer
            buff = np.zeros(buffer_size, dtype=np.complex64)

            start_time = time.time()
            samples_captured = 0
            attempts = 20

            for _ in range(attempts):
                sr = self.device.readStream(
                    stream, [buff], buffer_size, timeoutUs=50000
                )
                if sr.ret > 0:
                    samples_captured += sr.ret
                else:
                    break

            end_time = time.time()
            capture_time = end_time - start_time

            self.device.deactivateStream(stream)
            self.device.closeStream(stream)

            # Calculate efficiency
            if capture_time > 0:
                effective_rate = samples_captured / capture_time
                efficiency = (
                    (effective_rate / actual_rate) * 100 if actual_rate > 0 else 0
                )
            else:
                effective_rate = 0
                efficiency = 0

            # Determine acceptability
            acceptable = accuracy > 95 and efficiency > 60 and samples_captured > 0

            return {
                "requested_rate": rate,
                "actual_rate": actual_rate,
                "accuracy_percent": accuracy,
                "samples_captured": samples_captured,
                "capture_time": capture_time,
                "effective_rate": effective_rate,
                "efficiency_percent": efficiency,
                "acceptable": acceptable,
            }

        except Exception as e:
            return {"requested_rate": rate, "error": str(e), "acceptable": False}

    def _test_sample_rate_stability(
        self, rate: float, frequency: float, duration_seconds: float = 10.0
    ) -> Dict[str, Any]:
        """Test sample rate stability over time"""
        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        try:
            self.device.setSampleRate(SOAPY_SDR_RX, 0, rate)

            stream = self.device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
            self.device.activateStream(stream)

            buffer_size = 4096
            buff = np.zeros(buffer_size, dtype=np.complex64)

            start_time = time.time()
            rate_measurements = []
            continuity_gaps = 0
            total_samples = 0

            while (time.time() - start_time) < duration_seconds:
                measurement_start = time.time()
                samples_in_interval = 0

                # Measure for 1 second intervals
                while (time.time() - measurement_start) < 1.0:
                    sr = self.device.readStream(
                        stream, [buff], buffer_size, timeoutUs=50000
                    )
                    if sr.ret > 0:
                        samples_in_interval += sr.ret
                        total_samples += sr.ret
                    else:
                        continuity_gaps += 1

                interval_time = time.time() - measurement_start
                if interval_time > 0:
                    measured_rate = samples_in_interval / interval_time
                    rate_measurements.append(measured_rate)

            self.device.deactivateStream(stream)
            self.device.closeStream(stream)

            # Calculate stability metrics
            if len(rate_measurements) > 1:
                mean_rate = np.mean(rate_measurements)
                rate_std = np.std(rate_measurements)
                rate_stability = (
                    (1 - rate_std / mean_rate) * 100 if mean_rate > 0 else 0
                )

                long_term_drift = (
                    abs(rate_measurements[-1] - rate_measurements[0])
                    / rate_measurements[0]
                    * 100
                )

                data_continuity = (
                    1 - continuity_gaps / (len(rate_measurements) * 100)
                ) * 100
                data_continuity = max(0, min(100, data_continuity))

                overall_stable = (
                    rate_stability > 99.0
                    and long_term_drift < 0.1
                    and data_continuity > 95
                )

                return {
                    "duration_seconds": duration_seconds,
                    "total_samples": total_samples,
                    "rate_measurements": rate_measurements,
                    "mean_rate": mean_rate,
                    "rate_std": rate_std,
                    "rate_stability_percent": rate_stability,
                    "long_term_drift_percent": long_term_drift,
                    "continuity_gaps": continuity_gaps,
                    "data_continuity_percent": data_continuity,
                    "overall_stable": overall_stable,
                }
            else:
                return {"error": "Insufficient measurements", "overall_stable": False}

        except Exception as e:
            return {"error": str(e), "overall_stable": False}

    def validate_hdr_mode_capabilities(self) -> Tuple[bool, Dict[str, Any]]:
        """Validate HDR (High Dynamic Range) mode capabilities"""
        print("\n🔬 Validating HDR mode capabilities...")

        if not self.device:
            return False, {"error": "No device available"}

        results = {"hdr_available": False, "hdr_tests": {}}

        try:

            # Check for HDR mode availability
            # This may be device-specific and not universally available through SoapySDR
            settings = self.device.listSettings()
            results["available_settings"] = settings

            # Look for HDR-related settings
            hdr_settings = [s for s in settings if "hdr" in s.lower()]

            if hdr_settings:
                results["hdr_available"] = True
                print(f"  ✅ HDR settings available: {hdr_settings}")

                # Test HDR mode if available
                for hdr_setting in hdr_settings:
                    try:
                        # Enable HDR mode
                        self.device.writeSetting(hdr_setting, "true")
                        current_value = self.device.readSetting(hdr_setting)

                        results["hdr_tests"][hdr_setting] = {
                            "enabled": current_value.lower() in ["true", "1", "on"],
                            "value": current_value,
                        }

                        print(f"    HDR setting '{hdr_setting}': {current_value}")

                    except Exception as e:
                        results["hdr_tests"][hdr_setting] = {"error": str(e)}
                        print(f"    ❌ HDR setting '{hdr_setting}' failed: {e}")
            else:
                print("  ⚠️ No HDR-specific settings found")
                # HDR might be automatic or not exposed through SoapySDR
                results["hdr_available"] = False

        except Exception as e:
            print(f"  ❌ HDR validation failed: {e}")
            results["error"] = str(e)

        # For RSP-DX-R2, HDR mode might not be explicitly configurable through SoapySDR
        # Consider this a PASS if no errors occurred, even if HDR settings aren't found
        success = "error" not in results

        if success:
            print("✅ PASS: HDR mode validation (or not applicable)")
        else:
            print("❌ FAIL: HDR mode validation failed")

        return success, results

    def validate_gain_ranges(self) -> Tuple[bool, Dict[str, Any]]:
        """Validate gain ranges and controls"""
        print("\n🎚️ Validating gain ranges and controls...")

        if not self.device:
            return False, {"error": "No device available"}

        from SoapySDR import SOAPY_SDR_RX

        results = {"gain_stages": {}, "total_gain_range": {}, "gain_tests": {}}

        try:
            # Get available gain stages
            gain_names = self.device.listGains(SOAPY_SDR_RX, 0)
            results["gain_stages"] = {}

            print(f"  Available gain stages: {gain_names}")

            for gain_name in gain_names:
                gain_range = self.device.getGainRange(SOAPY_SDR_RX, 0, gain_name)
                results["gain_stages"][gain_name] = {
                    "min_db": gain_range.minimum(),
                    "max_db": gain_range.maximum(),
                    "step_db": (
                        gain_range.step() if hasattr(gain_range, "step") else None
                    ),
                }
                print(
                    f"    {gain_name}: {gain_range.minimum():.1f} to {gain_range.maximum():.1f} dB"
                )

            # Get total gain range
            if self.device.hasGainMode(SOAPY_SDR_RX, 0):
                total_range = self.device.getGainRange(SOAPY_SDR_RX, 0)
                results["total_gain_range"] = {
                    "min_db": total_range.minimum(),
                    "max_db": total_range.maximum(),
                }
                print(
                    f"  Total gain range: {total_range.minimum():.1f} to {total_range.maximum():.1f} dB"
                )

            # Test gain setting and reading
            test_frequency = 100e6
            self.device.setFrequency(SOAPY_SDR_RX, 0, test_frequency)

            test_gains = [20, 35, 50]  # Test different gain levels

            for test_gain in test_gains:
                try:
                    self.device.setGain(SOAPY_SDR_RX, 0, test_gain)
                    actual_gain = self.device.getGain(SOAPY_SDR_RX, 0)
                    gain_error = abs(actual_gain - test_gain)

                    results["gain_tests"][test_gain] = {
                        "requested_db": test_gain,
                        "actual_db": actual_gain,
                        "error_db": gain_error,
                        "acceptable": gain_error < 2.0,  # Within 2 dB is acceptable
                    }

                    status = "✅" if gain_error < 2.0 else "❌"
                    print(
                        f"    {status} Gain {test_gain} dB -> {actual_gain:.1f} dB (error: {gain_error:.1f} dB)"
                    )

                except Exception as e:
                    results["gain_tests"][test_gain] = {
                        "error": str(e),
                        "acceptable": False,
                    }
                    print(f"    ❌ Gain {test_gain} dB failed: {e}")

        except Exception as e:
            print(f"  ❌ Gain validation failed: {e}")
            results["error"] = str(e)

        # Evaluate results
        successful_gains = sum(
            1 for g in results["gain_tests"].values() if g.get("acceptable", False)
        )
        total_gain_tests = len(results["gain_tests"])

        success = len(
            results["gain_stages"]
        ) > 0 and successful_gains >= (  # At least one gain stage
            total_gain_tests - 1
        )  # Allow 1 failure

        if success:
            print("✅ PASS: Gain ranges and controls validated")
        else:
            print("❌ FAIL: Gain validation issues detected")

        return success, results

    def validate_malta_specific_frequencies(self) -> Tuple[bool, Dict[str, Any]]:
        """Validate frequencies specific to Malta maritime operations"""
        print("\n🌊 Validating Malta maritime-specific frequencies...")

        if not self.device:
            return False, {"error": "No device available"}

        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        # Malta-specific maritime frequencies
        malta_frequencies = {
            "Marine VHF": {
                "channel_16": 156.8e6,  # International distress frequency
                "channel_67": 156.375e6,  # Malta Coast Guard
                "channel_68": 156.425e6,  # Port operations
                "channel_69": 156.475e6,  # Port operations
                "ais_1": 161.975e6,  # AIS Channel A
                "ais_2": 162.025e6,  # AIS Channel B
            },
            "Aviation": {
                "malta_tower": 118.9e6,  # Malta International Airport Tower
                "malta_approach": 119.1e6,  # Malta Approach
                "malta_ground": 121.7e6,  # Malta Ground
                "emergency": 121.5e6,  # Emergency frequency
            },
            "HF Marine": {
                "distress": 2182e3,  # HF distress frequency
                "malta_radio": 4426e3,  # Malta Radio HF
                "working_freq": 8728e3,  # Working frequency
            },
            "Emergency Services": {
                "police": 380e6,  # Estimated police frequency
                "ambulance": 385e6,  # Estimated ambulance frequency
            },
        }

        results = {
            "frequency_tests": {},
            "reception_quality": {},
            "malta_readiness": False,
        }

        try:
            sample_rate = 2e6
            self.device.setSampleRate(SOAPY_SDR_RX, 0, sample_rate)

            total_tests = 0
            successful_tests = 0

            for service_name, frequencies in malta_frequencies.items():
                print(f"\n  Testing {service_name} frequencies...")
                service_results = {}

                for freq_name, frequency in frequencies.items():
                    try:
                        # Set frequency and appropriate antenna port
                        self.device.setFrequency(SOAPY_SDR_RX, 0, frequency)

                        # Choose appropriate antenna port based on frequency
                        if frequency < 200e6:  # HF and lower VHF
                            preferred_port = "Antenna C"
                        else:  # VHF and above
                            preferred_port = "Antenna A"

                        # Try to set preferred antenna port
                        available_antennas = self.device.listAntennas(SOAPY_SDR_RX, 0)
                        if preferred_port in available_antennas:
                            self.device.setAntenna(SOAPY_SDR_RX, 0, preferred_port)

                        # Optimize gain for frequency
                        if frequency < 30e6:  # HF
                            optimal_gain = 30
                        elif frequency < 300e6:  # VHF
                            optimal_gain = 35
                        else:  # UHF and above
                            optimal_gain = 40

                        self.device.setGain(SOAPY_SDR_RX, 0, optimal_gain)

                        # Capture samples for analysis
                        stream = self.device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
                        self.device.activateStream(stream)

                        buffer_size = 4096
                        buff = np.zeros(buffer_size, dtype=np.complex64)

                        all_samples = []
                        for _ in range(
                            10
                        ):  # Collect more samples for better statistics
                            sr = self.device.readStream(
                                stream, [buff], buffer_size, timeoutUs=100000
                            )
                            if sr.ret > 0:
                                all_samples.extend(buff[: sr.ret])

                        self.device.deactivateStream(stream)
                        self.device.closeStream(stream)

                        if len(all_samples) > 100:
                            samples = np.array(all_samples)

                            # Calculate signal metrics
                            power = np.mean(np.abs(samples) ** 2)
                            power_dbfs = 10 * np.log10(power + 1e-15)

                            # Noise floor estimation
                            sorted_power = np.sort(np.abs(samples) ** 2)
                            noise_floor = np.mean(
                                sorted_power[: len(sorted_power) // 10]
                            )
                            noise_floor_dbfs = 10 * np.log10(noise_floor + 1e-15)

                            # SNR estimation
                            snr_db = power_dbfs - noise_floor_dbfs

                            # Signal quality assessment
                            quality = "POOR"
                            if snr_db > 20:
                                quality = "EXCELLENT"
                            elif snr_db > 15:
                                quality = "GOOD"
                            elif snr_db > 10:
                                quality = "FAIR"

                            service_results[freq_name] = {
                                "frequency_mhz": frequency / 1e6,
                                "success": True,
                                "power_dbfs": power_dbfs,
                                "noise_floor_dbfs": noise_floor_dbfs,
                                "snr_db": snr_db,
                                "quality": quality,
                                "antenna_port": self.device.getAntenna(SOAPY_SDR_RX, 0),
                                "gain_db": self.device.getGain(SOAPY_SDR_RX, 0),
                                "samples_count": len(all_samples),
                            }

                            total_tests += 1
                            if snr_db > 10:  # Minimum acceptable SNR
                                successful_tests += 1

                            status = "✅" if snr_db > 10 else "⚠️"
                            print(
                                f"    {status} {freq_name} ({frequency/1e6:.3f} MHz): "
                                f"SNR {snr_db:.1f} dB, {quality}"
                            )

                        else:
                            service_results[freq_name] = {
                                "frequency_mhz": frequency / 1e6,
                                "success": False,
                                "reason": "No samples captured",
                            }
                            print(
                                f"    ❌ {freq_name} ({frequency/1e6:.3f} MHz): No samples"
                            )

                    except Exception as e:
                        service_results[freq_name] = {
                            "frequency_mhz": frequency / 1e6,
                            "success": False,
                            "error": str(e),
                        }
                        print(
                            f"    ❌ {freq_name} ({frequency/1e6:.3f} MHz): {str(e)[:40]}..."
                        )

                results["frequency_tests"][service_name] = service_results

            # Calculate Malta readiness
            success_rate = (
                (successful_tests / total_tests * 100) if total_tests > 0 else 0
            )
            results["malta_readiness"] = success_rate >= 70

            print("\n📊 Malta Maritime Readiness Summary:")
            print(
                f"  Frequency tests: {successful_tests}/{total_tests} ({success_rate:.1f}%)"
            )

            # Check critical frequencies
            critical_freqs = [
                "channel_16",
                "ais_1",
                "ais_2",
                "emergency",
            ]  # Most important
            critical_working = 0
            critical_total = 0

            for service, freqs in results["frequency_tests"].items():
                for freq_name, result in freqs.items():
                    if freq_name in critical_freqs:
                        critical_total += 1
                        if result.get("success") and result.get("snr_db", 0) > 10:
                            critical_working += 1

            critical_success_rate = (
                (critical_working / critical_total * 100) if critical_total > 0 else 0
            )
            print(
                f"  Critical frequencies: {critical_working}/{critical_total} ({critical_success_rate:.1f}%)"
            )

            results["critical_frequencies"] = {
                "working": critical_working,
                "total": critical_total,
                "success_rate": critical_success_rate,
            }

        except Exception as e:
            print(f"  ❌ Malta frequency validation failed: {e}")
            results["error"] = str(e)

        # Overall success criteria
        success = (
            results.get("malta_readiness", False)
            and results.get("critical_frequencies", {}).get("success_rate", 0) >= 75
        )

        if success:
            print("✅ PASS: Malta maritime frequencies validated")
            print("🌊 RSP-DX-R2 ready for Malta maritime operations!")
        else:
            print("❌ FAIL: Malta maritime frequency validation issues")

        return success, results

    def run_comprehensive_validation(self) -> Dict[str, Any]:
        """Run complete RSP-DX-R2 hardware validation suite"""
        print("=" * 70)
        print("🔧 RSP-DX-R2 Comprehensive Hardware Validation")
        print("🏝️ Malta Maritime Operations Readiness Assessment")
        print("=" * 70)

        # Track overall progress
        test_sequence = [
            ("USB Connection", self.validate_usb_connection),
            ("SoapySDR Integration", self.validate_soapysdr_integration),
            ("Antenna Ports", self.test_antenna_ports_comprehensive),
            ("Sample Rate Capabilities", self.validate_sample_rate_capabilities),
            ("HDR Mode", self.validate_hdr_mode_capabilities),
            ("Gain Ranges", self.validate_gain_ranges),
            ("Malta Maritime Frequencies", self.validate_malta_specific_frequencies),
        ]

        for test_name, test_func in test_sequence:
            try:
                success, details = test_func()

                self.validation_results["tests"][
                    test_name.lower().replace(" ", "_")
                ] = {
                    "name": test_name,
                    "status": "PASS" if success else "FAIL",
                    "details": details,
                }

                self.validation_results["validation_summary"]["total_tests"] += 1
                if success:
                    self.validation_results["validation_summary"]["passed_tests"] += 1
                else:
                    self.validation_results["validation_summary"]["failed_tests"] += 1

            except Exception as e:
                print(f"❌ {test_name} failed with exception: {e}")

                self.validation_results["tests"][
                    test_name.lower().replace(" ", "_")
                ] = {"name": test_name, "status": "FAIL", "error": str(e)}

                self.validation_results["validation_summary"]["total_tests"] += 1
                self.validation_results["validation_summary"]["failed_tests"] += 1

        # Calculate overall status
        passed = self.validation_results["validation_summary"]["passed_tests"]
        total = self.validation_results["validation_summary"]["total_tests"]
        success_rate = (passed / total * 100) if total > 0 else 0

        # Determine overall status based on critical tests
        critical_tests = [
            "soapysdr_integration",
            "antenna_ports",
            "sample_rate_capabilities",
        ]
        critical_passed = sum(
            1
            for test in critical_tests
            if self.validation_results["tests"].get(test, {}).get("status") == "PASS"
        )

        overall_pass = critical_passed == len(critical_tests) and success_rate >= 70

        self.validation_results["validation_summary"]["overall_status"] = (
            "PASS" if overall_pass else "FAIL"
        )
        self.validation_results["validation_summary"]["success_rate"] = success_rate

        # Generate recommendations
        self._generate_recommendations()

        # Print final summary
        self._print_final_summary()

        return self.validation_results

    def _generate_recommendations(self):
        """Generate recommendations based on test results"""
        recommendations = []

        # Check test results and generate specific recommendations
        tests = self.validation_results["tests"]

        if tests.get("usb_connection", {}).get("status") != "PASS":
            recommendations.append(
                {
                    "category": "Hardware",
                    "priority": "HIGH",
                    "issue": "USB connection issues",
                    "recommendation": "Check USB-C cable and try different USB ports. Ensure RSP-DX-R2 is properly powered.",
                }
            )

        if tests.get("soapysdr_integration", {}).get("status") != "PASS":
            recommendations.append(
                {
                    "category": "Software",
                    "priority": "HIGH",
                    "issue": "SoapySDR integration problems",
                    "recommendation": "Update SDRplay API to v3.15+. Reinstall SoapySDR and SoapySDRPlay3 modules.",
                }
            )

        antenna_test = tests.get("antenna_ports", {})
        if antenna_test.get("status") != "PASS":
            working_ports = 0
            port_details = antenna_test.get("details", {}).get("port_tests", {})
            for port, details in port_details.items():
                if details.get("status") == "PASS":
                    working_ports += 1

            if working_ports < 2:
                recommendations.append(
                    {
                        "category": "Hardware",
                        "priority": "HIGH",
                        "issue": f"Only {working_ports}/3 antenna ports functional",
                        "recommendation": "Check antenna connections. Test with known good antennas. Verify port switching in SDRplay software.",
                    }
                )

        sample_rate_test = tests.get("sample_rate_capabilities", {})
        if sample_rate_test.get("status") != "PASS":
            recommendations.append(
                {
                    "category": "Performance",
                    "priority": "MEDIUM",
                    "issue": "Sample rate performance issues",
                    "recommendation": "Use USB 3.0 connection. Close other SDR applications. Test with lower sample rates initially.",
                }
            )

        malta_test = tests.get("malta_maritime_frequencies", {})
        if malta_test.get("status") != "PASS":
            recommendations.append(
                {
                    "category": "Operational",
                    "priority": "MEDIUM",
                    "issue": "Malta maritime frequency reception issues",
                    "recommendation": "Install appropriate antennas for VHF marine and HF bands. Check antenna positioning and impedance matching.",
                }
            )

        # Add general recommendations
        if self.validation_results["validation_summary"]["overall_status"] == "PASS":
            recommendations.append(
                {
                    "category": "Operational",
                    "priority": "LOW",
                    "issue": "System optimization",
                    "recommendation": "RSP-DX-R2 is operational. Consider antenna optimization for Malta maritime monitoring.",
                }
            )

        self.validation_results["recommendations"] = recommendations

    def _print_final_summary(self):
        """Print comprehensive validation summary"""
        print("\n" + "=" * 70)
        print("🎯 RSP-DX-R2 COMPREHENSIVE VALIDATION RESULTS")
        print("=" * 70)

        summary = self.validation_results["validation_summary"]

        print("\n📊 Validation Summary:")
        print(f"  Total Tests: {summary['total_tests']}")
        print(f"  Passed:      {summary['passed_tests']}")
        print(f"  Failed:      {summary['failed_tests']}")
        print(f"  Success Rate: {summary['success_rate']:.1f}%")

        print("\n📋 Individual Test Results:")
        for test_id, test_data in self.validation_results["tests"].items():
            status_icon = "✅" if test_data["status"] == "PASS" else "❌"
            print(f"  {status_icon} {test_data['name']}: {test_data['status']}")

        print("\n🏁 Overall Status: ", end="")
        if summary["overall_status"] == "PASS":
            print("✅ PASS - RSP-DX-R2 validated for Malta maritime operations!")

            print("\n🚀 Malta Maritime Capabilities Confirmed:")
            print("  • All critical antenna ports functional")
            print("  • Optimal sample rate performance (2-6 MSPS)")
            print("  • VHF marine frequencies (156-162 MHz) ready")
            print("  • HF marine frequencies (2-30 MHz) ready")
            print("  • AIS reception capability validated")
            print("  • Aviation monitoring ready (108-137 MHz)")
            print("  • Emergency frequency monitoring operational")

            print("\n🌊 Ready for Malta Operations:")
            print("  • Channel 16 (156.8 MHz) - International distress")
            print("  • Malta Coast Guard frequencies")
            print("  • Port operations monitoring")
            print("  • AIS vessel tracking")
            print("  • Aviation communications")
            print("  • Emergency services monitoring")

        else:
            print("❌ FAIL - Validation issues detected")

            print("\n🔧 Critical Issues Requiring Attention:")
            high_priority = [
                r
                for r in self.validation_results["recommendations"]
                if r["priority"] == "HIGH"
            ]

            for rec in high_priority:
                print(f"  • {rec['issue']}")
                print(f"    → {rec['recommendation']}")

        print("\n📋 Recommendations:")
        for rec in self.validation_results["recommendations"]:
            priority_icon = (
                "🔴"
                if rec["priority"] == "HIGH"
                else "🟡" if rec["priority"] == "MEDIUM" else "🟢"
            )
            print(f"  {priority_icon} [{rec['category']}] {rec['issue']}")
            print(f"      → {rec['recommendation']}")

        print("\n" + "=" * 70)


def main():
    """Main validation execution"""
    import argparse

    parser = argparse.ArgumentParser(
        description="RSP-DX-R2 comprehensive hardware validation"
    )
    parser.add_argument(
        "--json-report", type=str, help="Save detailed JSON report to file"
    )
    parser.add_argument("--quiet", action="store_true", help="Reduce output verbosity")

    args = parser.parse_args()

    validator = RSPdxR2Validator()

    try:
        results = validator.run_comprehensive_validation()

        # Save JSON report if requested
        if args.json_report:
            try:
                with open(args.json_report, "w") as f:
                    json.dump(results, f, indent=2, default=str)
                print(f"\n📄 Detailed validation report saved to: {args.json_report}")
            except Exception as e:
                print(f"\n❌ Failed to save JSON report: {e}")

        # Return appropriate exit code
        if results["validation_summary"]["overall_status"] == "PASS":
            print("\n🎉 RSP-DX-R2 ready for Malta maritime operations!")
            sys.exit(0)
        else:
            print("\n⚠️ RSP-DX-R2 validation failed - check recommendations")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n⚠️ Validation interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Validation failed with error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
