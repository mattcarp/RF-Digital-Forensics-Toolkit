#!/usr/bin/env python3
"""
RSP-DX-R2 Sample Rate Validator

Comprehensive sample rate testing and validation script for RSP-DX-R2.
Focuses on optimal 2-6 MSPS range and validates performance characteristics.

Author: Matt Carpenter
Project: RF Digital Forensics Toolkit
Location: Malta Maritime Operations
"""

import json
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict

import numpy as np


@dataclass
class SampleRateTest:
    """Data class for individual sample rate test results"""

    rate_msps: float
    requested_rate: float
    actual_rate: float
    accuracy_percent: float
    samples_captured: int
    capture_time_seconds: float
    effective_rate_msps: float
    efficiency_percent: float
    buffer_underruns: int
    buffer_overruns: int
    jitter_us: float
    stability_score: float
    acceptable: bool
    test_timestamp: str


class RSPdxR2SampleRateValidator:
    """Comprehensive sample rate validation for RSP-DX-R2"""

    def __init__(self):
        self.device = None
        self.validation_results = {
            "timestamp": datetime.now().isoformat(),
            "model": "RSP-DX-R2",
            "location": "Malta Maritime Operations",
            "test_summary": {
                "total_rates_tested": 0,
                "optimal_rates_passed": 0,
                "extended_rates_passed": 0,
                "overall_status": "UNKNOWN",
            },
            "optimal_range_results": {},  # 2-6 MSPS
            "extended_range_results": {},  # Outside optimal range
            "stability_tests": {},
            "stress_tests": {},
            "maritime_scenario_tests": {},
            "performance_analysis": {},
            "recommendations": [],
        }

        # RSP-DX-R2 sample rate definitions
        self.optimal_rates_msps = [
            2.0,
            2.5,
            3.0,
            4.0,
            5.0,
            6.0,
        ]  # Optimal performance range
        self.extended_rates_msps = [0.5, 1.0, 8.0, 10.0]  # Extended range
        self.stress_test_rates_msps = [6.0, 8.0, 10.0]  # High-rate stress testing

        # Maritime monitoring scenarios
        self.maritime_scenarios = {
            "Marine_VHF_Monitoring": {
                "sample_rate_msps": 2.0,
                "center_frequency_mhz": 156.8,
                "bandwidth_khz": 25,
                "description": "VHF marine channel monitoring",
            },
            "AIS_Reception": {
                "sample_rate_msps": 2.5,
                "center_frequency_mhz": 162.0,
                "bandwidth_khz": 50,
                "description": "AIS vessel tracking",
            },
            "Aviation_Monitoring": {
                "sample_rate_msps": 3.0,
                "center_frequency_mhz": 118.9,
                "bandwidth_khz": 25,
                "description": "Aviation communications",
            },
            "Wideband_Scanning": {
                "sample_rate_msps": 6.0,
                "center_frequency_mhz": 400.0,
                "bandwidth_khz": 6000,
                "description": "Wide spectrum scanning",
            },
        }

    def initialize_device(self) -> bool:
        """Initialize RSP-DX-R2 device connection"""
        try:
            import SoapySDR
            from SoapySDR import SOAPY_SDR_RX

            print("🔌 Initializing RSP-DX-R2 for sample rate testing...")

            # Create device
            args = dict(driver="sdrplay")
            self.device = SoapySDR.Device(args)

            # Get device information
            hw_info = self.device.getHardwareInfo()
            print(f"   Hardware: {self.device.getHardwareKey()}")
            print(f"   Driver: {self.device.getDriverKey()}")

            # Get supported sample rates
            supported_rates = self.device.listSampleRates(SOAPY_SDR_RX, 0)
            print(
                f"   Supported rates: {len(supported_rates)} rates from "
                f"{min(supported_rates)/1e6:.1f} to {max(supported_rates)/1e6:.1f} MSPS"
            )

            # Set initial configuration
            self.device.setFrequency(SOAPY_SDR_RX, 0, 100e6)  # 100 MHz test frequency
            self.device.setGain(SOAPY_SDR_RX, 0, 35)  # Medium gain

            print("✅ RSP-DX-R2 initialized for sample rate validation")
            return True

        except ImportError:
            print("❌ SoapySDR not available")
            return False
        except Exception as e:
            print(f"❌ Device initialization failed: {e}")
            return False

    def test_sample_rate_accuracy(self, rate_msps: float) -> SampleRateTest:
        """Test accuracy and performance of a specific sample rate"""
        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        rate_hz = rate_msps * 1e6
        test_start_time = datetime.now()

        print(f"   Testing {rate_msps} MSPS...")

        try:
            # Set sample rate
            self.device.setSampleRate(SOAPY_SDR_RX, 0, rate_hz)
            actual_rate = self.device.getSampleRate(SOAPY_SDR_RX, 0)
            actual_rate_msps = actual_rate / 1e6

            # Calculate accuracy
            accuracy = (1 - abs(actual_rate - rate_hz) / rate_hz) * 100

            # Setup streaming
            stream = self.device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
            self.device.activateStream(stream)

            # Performance measurement
            buffer_size = int(rate_hz * 0.01)  # 10ms buffer
            buff = np.zeros(buffer_size, dtype=np.complex64)

            # Measure capture performance
            capture_start = time.time()
            samples_captured = 0
            buffer_underruns = 0
            buffer_overruns = 0
            read_times = []

            # Capture for 2 seconds
            target_duration = 2.0
            while (time.time() - capture_start) < target_duration:
                read_start = time.time()

                sr = self.device.readStream(
                    stream, [buff], buffer_size, timeoutUs=50000
                )

                read_end = time.time()
                read_time = read_end - read_start
                read_times.append(read_time)

                if sr.ret > 0:
                    samples_captured += sr.ret
                elif sr.ret == -1:  # Timeout
                    buffer_underruns += 1
                elif sr.ret == -2:  # Overflow
                    buffer_overruns += 1
                    samples_captured += buffer_size  # Assume full buffer

            capture_end = time.time()
            capture_time = capture_end - capture_start

            # Cleanup
            self.device.deactivateStream(stream)
            self.device.closeStream(stream)

            # Calculate performance metrics
            effective_rate = samples_captured / capture_time
            effective_rate_msps = effective_rate / 1e6
            efficiency = (effective_rate / actual_rate) * 100 if actual_rate > 0 else 0

            # Calculate timing jitter
            if read_times:
                expected_read_time = buffer_size / actual_rate
                jitter_us = np.std(read_times) * 1e6  # Convert to microseconds
            else:
                jitter_us = 999999  # Large number to indicate failure

            # Stability score (0-100, higher is better)
            stability_score = self._calculate_stability_score(
                accuracy, efficiency, buffer_underruns, buffer_overruns, jitter_us
            )

            # Determine if rate is acceptable
            acceptable = (
                accuracy > 99.0  # <1% rate error
                and efficiency > 80  # >80% efficiency
                and buffer_underruns < 5  # <5 underruns in 2 seconds
                and buffer_overruns < 2  # <2 overruns in 2 seconds
                and stability_score > 70  # Stability score > 70
            )

            result = SampleRateTest(
                rate_msps=rate_msps,
                requested_rate=rate_hz,
                actual_rate=actual_rate,
                accuracy_percent=accuracy,
                samples_captured=samples_captured,
                capture_time_seconds=capture_time,
                effective_rate_msps=effective_rate_msps,
                efficiency_percent=efficiency,
                buffer_underruns=buffer_underruns,
                buffer_overruns=buffer_overruns,
                jitter_us=jitter_us,
                stability_score=stability_score,
                acceptable=acceptable,
                test_timestamp=test_start_time.isoformat(),
            )

            status = "✅" if acceptable else "❌"
            print(
                f"     {status} Accuracy: {accuracy:.2f}%, "
                f"Efficiency: {efficiency:.1f}%, "
                f"Stability: {stability_score:.0f}"
            )

            return result

        except Exception as e:
            print(f"     ❌ Test failed: {e}")

            # Return failed test result
            return SampleRateTest(
                rate_msps=rate_msps,
                requested_rate=rate_hz,
                actual_rate=0,
                accuracy_percent=0,
                samples_captured=0,
                capture_time_seconds=0,
                effective_rate_msps=0,
                efficiency_percent=0,
                buffer_underruns=999,
                buffer_overruns=999,
                jitter_us=999999,
                stability_score=0,
                acceptable=False,
                test_timestamp=test_start_time.isoformat(),
            )

    def test_optimal_range(self) -> Dict[str, Any]:
        """Test RSP-DX-R2 optimal sample rate range (2-6 MSPS)"""
        print("\n⚡ Testing RSP-DX-R2 optimal sample rate range (2-6 MSPS)...")

        results = {
            "range_description": "2-6 MSPS optimal performance range",
            "rates_tested": {},
            "performance_summary": {},
        }

        successful_tests = 0
        total_tests = len(self.optimal_rates_msps)

        for rate_msps in self.optimal_rates_msps:
            test_result = self.test_sample_rate_accuracy(rate_msps)
            results["rates_tested"][f"{rate_msps}_msps"] = test_result.__dict__

            if test_result.acceptable:
                successful_tests += 1

        # Performance summary
        success_rate = (successful_tests / total_tests) * 100 if total_tests > 0 else 0

        results["performance_summary"] = {
            "rates_tested": total_tests,
            "rates_passed": successful_tests,
            "success_rate_percent": success_rate,
            "range_operational": success_rate >= 80,  # At least 80% must pass
        }

        print("\n📊 Optimal Range Summary:")
        print(f"   Rates tested: {total_tests}")
        print(f"   Rates passed: {successful_tests}")
        print(f"   Success rate: {success_rate:.0f}%")

        if results["performance_summary"]["range_operational"]:
            print("✅ OPTIMAL RANGE OPERATIONAL")
        else:
            print("❌ OPTIMAL RANGE ISSUES DETECTED")

        return results

    def test_extended_range(self) -> Dict[str, Any]:
        """Test extended sample rate range (outside 2-6 MSPS)"""
        print("\n📡 Testing extended sample rate range...")

        results = {
            "range_description": "Extended range outside 2-6 MSPS",
            "rates_tested": {},
            "performance_summary": {},
        }

        successful_tests = 0
        total_tests = len(self.extended_rates_msps)

        for rate_msps in self.extended_rates_msps:
            test_result = self.test_sample_rate_accuracy(rate_msps)
            results["rates_tested"][f"{rate_msps}_msps"] = test_result.__dict__

            if test_result.acceptable:
                successful_tests += 1

        # Performance summary
        success_rate = (successful_tests / total_tests) * 100 if total_tests > 0 else 0

        results["performance_summary"] = {
            "rates_tested": total_tests,
            "rates_passed": successful_tests,
            "success_rate_percent": success_rate,
            "extended_functional": success_rate
            >= 50,  # Lower requirement for extended range
        }

        print("\n📊 Extended Range Summary:")
        print(f"   Rates tested: {total_tests}")
        print(f"   Rates passed: {successful_tests}")
        print(f"   Success rate: {success_rate:.0f}%")

        return results

    def test_long_term_stability(
        self, rate_msps: float, duration_minutes: float = 5.0
    ) -> Dict[str, Any]:
        """Test sample rate stability over extended period"""
        print(
            f"\n⏱️ Testing long-term stability at {rate_msps} MSPS for {duration_minutes} minutes..."
        )

        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        results = {
            "test_rate_msps": rate_msps,
            "duration_minutes": duration_minutes,
            "measurements": [],
            "stability_analysis": {},
            "thermal_drift_analysis": {},
            "long_term_reliability": False,
        }

        try:
            rate_hz = rate_msps * 1e6
            self.device.setSampleRate(SOAPY_SDR_RX, 0, rate_hz)

            stream = self.device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
            self.device.activateStream(stream)

            buffer_size = int(rate_hz * 0.1)  # 100ms buffer
            buff = np.zeros(buffer_size, dtype=np.complex64)

            test_start = time.time()
            measurement_interval = 30.0  # Measure every 30 seconds
            next_measurement = test_start + measurement_interval

            print("   Progress: ", end="", flush=True)

            while (time.time() - test_start) < (duration_minutes * 60):
                current_time = time.time()

                # Take measurement every interval
                if current_time >= next_measurement:
                    measurement_start = time.time()
                    samples_in_interval = 0
                    errors_in_interval = 0

                    # Measure for 5 seconds
                    interval_end = measurement_start + 5.0
                    while time.time() < interval_end:
                        sr = self.device.readStream(
                            stream, [buff], buffer_size, timeoutUs=50000
                        )
                        if sr.ret > 0:
                            samples_in_interval += sr.ret
                        else:
                            errors_in_interval += 1

                    measurement_duration = time.time() - measurement_start
                    measured_rate = samples_in_interval / measurement_duration
                    rate_error_percent = abs(measured_rate - rate_hz) / rate_hz * 100

                    measurement = {
                        "elapsed_minutes": (current_time - test_start) / 60,
                        "measured_rate_msps": measured_rate / 1e6,
                        "rate_error_percent": rate_error_percent,
                        "errors_in_interval": errors_in_interval,
                        "timestamp": datetime.now().isoformat(),
                    }

                    results["measurements"].append(measurement)

                    print(".", end="", flush=True)
                    next_measurement = current_time + measurement_interval

                # Brief pause to avoid overwhelming CPU
                time.sleep(0.1)

            self.device.deactivateStream(stream)
            self.device.closeStream(stream)

            print(" ✅")

            # Analyze stability
            if results["measurements"]:
                rate_errors = [m["rate_error_percent"] for m in results["measurements"]]
                error_counts = [
                    m["errors_in_interval"] for m in results["measurements"]
                ]

                results["stability_analysis"] = {
                    "avg_rate_error_percent": np.mean(rate_errors),
                    "max_rate_error_percent": np.max(rate_errors),
                    "rate_error_std_percent": np.std(rate_errors),
                    "total_errors": sum(error_counts),
                    "error_rate_per_minute": sum(error_counts) / duration_minutes,
                }

                # Thermal drift analysis (rate error trend over time)
                if len(rate_errors) >= 3:
                    drift_slope = np.polyfit(range(len(rate_errors)), rate_errors, 1)[0]
                    results["thermal_drift_analysis"] = {
                        "drift_slope_percent_per_measurement": drift_slope,
                        "significant_drift": abs(drift_slope)
                        > 0.01,  # >0.01% per measurement
                    }

                # Determine long-term reliability
                results["long_term_reliability"] = (
                    results["stability_analysis"]["avg_rate_error_percent"] < 0.1
                    and results["stability_analysis"]["error_rate_per_minute"] < 2.0
                    and not results["thermal_drift_analysis"].get(
                        "significant_drift", True
                    )
                )

                print(
                    f"   Average rate error: {results['stability_analysis']['avg_rate_error_percent']:.3f}%"
                )
                print(
                    f"   Error rate: {results['stability_analysis']['error_rate_per_minute']:.1f} errors/min"
                )

                if results["long_term_reliability"]:
                    print("   ✅ LONG-TERM STABILITY CONFIRMED")
                else:
                    print("   ⚠️ Long-term stability issues detected")

        except Exception as e:
            print(f"\n   ❌ Stability test failed: {e}")
            results["error"] = str(e)

        return results

    def test_maritime_scenarios(self) -> Dict[str, Any]:
        """Test sample rates in realistic maritime monitoring scenarios"""
        print("\n🌊 Testing maritime monitoring scenarios...")

        results = {"scenarios_tested": {}, "maritime_readiness": {}}

        operational_scenarios = 0

        for scenario_name, scenario_config in self.maritime_scenarios.items():
            print(f"   Testing {scenario_config['description']}...")

            rate_msps = scenario_config["sample_rate_msps"]
            center_freq = scenario_config["center_frequency_mhz"] * 1e6

            try:
                # Configure for scenario
                self.device.setFrequency(0, 0, center_freq)

                # Test the specific sample rate for this scenario
                test_result = self.test_sample_rate_accuracy(rate_msps)

                # Additional scenario-specific tests
                scenario_result = {
                    "configuration": scenario_config,
                    "sample_rate_test": test_result.__dict__,
                    "scenario_specific_tests": {},
                }

                # Test signal capture in this configuration
                capture_quality = self._test_scenario_capture_quality(
                    rate_msps, center_freq, scenario_config["bandwidth_khz"]
                )

                scenario_result["scenario_specific_tests"] = capture_quality

                # Determine scenario operability
                scenario_operational = test_result.acceptable and capture_quality.get(
                    "capture_quality_acceptable", False
                )

                scenario_result["operational"] = scenario_operational

                if scenario_operational:
                    operational_scenarios += 1

                results["scenarios_tested"][scenario_name] = scenario_result

                status = "✅" if scenario_operational else "❌"
                print(
                    f"     {status} {scenario_name}: {'OPERATIONAL' if scenario_operational else 'ISSUES'}"
                )

            except Exception as e:
                print(f"     ❌ {scenario_name}: {e}")
                results["scenarios_tested"][scenario_name] = {
                    "error": str(e),
                    "operational": False,
                }

        # Overall maritime readiness
        total_scenarios = len(self.maritime_scenarios)
        readiness_percent = (
            (operational_scenarios / total_scenarios * 100)
            if total_scenarios > 0
            else 0
        )

        results["maritime_readiness"] = {
            "operational_scenarios": operational_scenarios,
            "total_scenarios": total_scenarios,
            "readiness_percent": readiness_percent,
            "malta_ready": readiness_percent >= 75,  # 75% scenarios must be operational
        }

        print("\n📊 Maritime Readiness:")
        print(f"   Operational scenarios: {operational_scenarios}/{total_scenarios}")
        print(f"   Readiness: {readiness_percent:.0f}%")

        if results["maritime_readiness"]["malta_ready"]:
            print("✅ MALTA MARITIME OPERATIONS READY")
        else:
            print("❌ MARITIME READINESS INSUFFICIENT")

        return results

    def _test_scenario_capture_quality(
        self, rate_msps: float, center_freq: float, bandwidth_khz: float
    ) -> Dict[str, Any]:
        """Test capture quality for a specific maritime scenario"""
        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        try:
            rate_hz = rate_msps * 1e6

            stream = self.device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
            self.device.activateStream(stream)

            # Capture data for analysis
            buffer_size = 8192
            buff = np.zeros(buffer_size, dtype=np.complex64)
            all_samples = []

            for _ in range(20):  # Capture 20 buffers
                sr = self.device.readStream(
                    stream, [buff], buffer_size, timeoutUs=100000
                )
                if sr.ret > 0:
                    all_samples.extend(buff[: sr.ret])

            self.device.deactivateStream(stream)
            self.device.closeStream(stream)

            if len(all_samples) < 1000:
                return {
                    "capture_quality_acceptable": False,
                    "reason": "Insufficient samples",
                }

            # Analyze capture quality
            samples = np.array(all_samples)

            # Signal power and noise analysis
            power = np.mean(np.abs(samples) ** 2)
            power_dbfs = 10 * np.log10(power + 1e-15)

            # Spectral analysis for bandwidth utilization
            fft = np.fft.fft(samples[:8192])  # Use power-of-2 size
            psd = np.abs(fft) ** 2
            psd_db = 10 * np.log10(psd + 1e-15)

            # Check if signal occupies expected bandwidth
            bandwidth_samples = int(bandwidth_khz * 1000 / (rate_hz / len(psd)))
            center_bin = len(psd) // 2

            signal_bins = slice(
                center_bin - bandwidth_samples // 2, center_bin + bandwidth_samples // 2
            )
            signal_power = np.mean(psd_db[signal_bins])
            noise_power = np.mean(
                np.concatenate(
                    [
                        psd_db[: center_bin - bandwidth_samples],
                        psd_db[center_bin + bandwidth_samples :],
                    ]
                )
            )

            snr_db = signal_power - noise_power

            # Quality assessment
            capture_acceptable = (
                power_dbfs > -80  # Reasonable signal level
                and snr_db > 10  # Good SNR
                and len(all_samples) > 50000  # Sufficient data captured
            )

            return {
                "samples_captured": len(all_samples),
                "signal_power_dbfs": power_dbfs,
                "estimated_snr_db": snr_db,
                "bandwidth_utilization_percent": (bandwidth_samples / len(psd)) * 100,
                "capture_quality_acceptable": capture_acceptable,
            }

        except Exception as e:
            return {"error": str(e), "capture_quality_acceptable": False}

    def _calculate_stability_score(
        self,
        accuracy: float,
        efficiency: float,
        underruns: int,
        overruns: int,
        jitter_us: float,
    ) -> float:
        """Calculate overall stability score (0-100)"""
        score = 0.0

        # Accuracy component (0-30 points)
        if accuracy >= 99.9:
            score += 30
        elif accuracy >= 99.5:
            score += 25
        elif accuracy >= 99.0:
            score += 20
        elif accuracy >= 98.0:
            score += 10

        # Efficiency component (0-25 points)
        if efficiency >= 95:
            score += 25
        elif efficiency >= 90:
            score += 20
        elif efficiency >= 80:
            score += 15
        elif efficiency >= 70:
            score += 10

        # Buffer management component (0-25 points)
        total_buffer_issues = underruns + overruns
        if total_buffer_issues == 0:
            score += 25
        elif total_buffer_issues <= 2:
            score += 20
        elif total_buffer_issues <= 5:
            score += 15
        elif total_buffer_issues <= 10:
            score += 10

        # Timing jitter component (0-20 points)
        if jitter_us <= 10:
            score += 20
        elif jitter_us <= 50:
            score += 15
        elif jitter_us <= 100:
            score += 10
        elif jitter_us <= 500:
            score += 5

        return min(100.0, max(0.0, score))

    def generate_performance_report(self) -> None:
        """Generate comprehensive sample rate performance report"""
        print("\n" + "=" * 70)
        print("🎯 RSP-DX-R2 SAMPLE RATE PERFORMANCE REPORT")
        print("=" * 70)

        # Test summary
        summary = self.validation_results["test_summary"]
        print("\n📊 Test Summary:")
        print(f"   Total rates tested: {summary['total_rates_tested']}")
        print(f"   Optimal range (2-6 MSPS): {summary['optimal_rates_passed']} passed")
        print(f"   Extended range: {summary['extended_rates_passed']} passed")

        # Optimal range analysis
        if "optimal_range_results" in self.validation_results:
            optimal = self.validation_results["optimal_range_results"]
            if "performance_summary" in optimal:
                perf = optimal["performance_summary"]
                success_rate = perf.get("success_rate_percent", 0)
                status = "✅" if perf.get("range_operational", False) else "❌"
                print(f"\n⚡ Optimal Range (2-6 MSPS): {status}")
                print(f"   Success rate: {success_rate:.0f}%")

                if perf.get("range_operational", False):
                    print("   • All critical sample rates functional")
                    print("   • Ready for Malta maritime operations")
                    print("   • Optimal performance confirmed")

        # Maritime scenario readiness
        if "maritime_scenario_tests" in self.validation_results:
            maritime = self.validation_results["maritime_scenario_tests"]
            if "maritime_readiness" in maritime:
                readiness = maritime["maritime_readiness"]
                ready = readiness.get("malta_ready", False)
                readiness_percent = readiness.get("readiness_percent", 0)

                status = "✅" if ready else "❌"
                print(f"\n🌊 Malta Maritime Readiness: {status}")
                print(
                    f"   Operational scenarios: {readiness.get('operational_scenarios', 0)}/{readiness.get('total_scenarios', 0)}"
                )
                print(f"   Readiness: {readiness_percent:.0f}%")

        # Long-term stability
        if "stability_tests" in self.validation_results:
            stability = self.validation_results["stability_tests"]
            for rate, test_data in stability.items():
                if test_data.get("long_term_reliability", False):
                    print(f"   ⏱️ Long-term stability at {rate}: ✅")
                else:
                    print(f"   ⏱️ Long-term stability at {rate}: ⚠️")

        # Overall status
        print("\n🏁 Overall Status: ", end="")
        if summary["overall_status"] == "PASS":
            print("✅ RSP-DX-R2 SAMPLE RATE VALIDATION PASSED")
            print("\n🚀 System Capabilities Confirmed:")
            print("   • Optimal 2-6 MSPS range fully operational")
            print("   • Maritime monitoring scenarios validated")
            print("   • Long-term stability confirmed")
            print("   • Ready for Kenneth RF forensics operations")
            print("   • Malta maritime operations supported")

        else:
            print("❌ RSP-DX-R2 SAMPLE RATE VALIDATION FAILED")
            print("\n🔧 Issues Requiring Attention:")

            # Identify specific issues
            if (
                not self.validation_results.get("optimal_range_results", {})
                .get("performance_summary", {})
                .get("range_operational", False)
            ):
                print("   • Optimal sample rate range issues")
                print("   • Check USB connection quality")
                print("   • Ensure USB 3.0 for high sample rates")

            if (
                not self.validation_results.get("maritime_scenario_tests", {})
                .get("maritime_readiness", {})
                .get("malta_ready", False)
            ):
                print("   • Maritime scenario performance issues")
                print("   • May impact operational capabilities")

        print("\n" + "=" * 70)

    def run_comprehensive_validation(self) -> Dict[str, Any]:
        """Run complete sample rate validation suite"""
        print("=" * 70)
        print("⚡ RSP-DX-R2 COMPREHENSIVE SAMPLE RATE VALIDATION")
        print("🏝️ Malta Maritime Operations Performance Testing")
        print("=" * 70)

        if not self.initialize_device():
            return {"error": "Device initialization failed"}

        # Test optimal range (2-6 MSPS)
        optimal_results = self.test_optimal_range()
        self.validation_results["optimal_range_results"] = optimal_results

        optimal_passed = optimal_results["performance_summary"]["rates_passed"]
        self.validation_results["test_summary"]["optimal_rates_passed"] = optimal_passed

        # Test extended range
        extended_results = self.test_extended_range()
        self.validation_results["extended_range_results"] = extended_results

        extended_passed = extended_results["performance_summary"]["rates_passed"]
        self.validation_results["test_summary"][
            "extended_rates_passed"
        ] = extended_passed

        # Long-term stability test (5 minutes at 4 MSPS)
        print("\n⏱️ Running long-term stability test...")
        stability_results = self.test_long_term_stability(4.0, 5.0)
        self.validation_results["stability_tests"][
            "4_msps_stability"
        ] = stability_results

        # Maritime scenario testing
        maritime_results = self.test_maritime_scenarios()
        self.validation_results["maritime_scenario_tests"] = maritime_results

        # Calculate total rates tested
        total_rates = len(self.optimal_rates_msps) + len(self.extended_rates_msps)
        self.validation_results["test_summary"]["total_rates_tested"] = total_rates

        # Determine overall status
        overall_pass = (
            optimal_results["performance_summary"]["range_operational"]
            and stability_results.get("long_term_reliability", False)
            and maritime_results["maritime_readiness"]["malta_ready"]
        )

        self.validation_results["test_summary"]["overall_status"] = (
            "PASS" if overall_pass else "FAIL"
        )

        # Generate performance analysis
        self._generate_performance_analysis()

        # Generate final report
        self.generate_performance_report()

        return self.validation_results

    def _generate_performance_analysis(self) -> None:
        """Generate detailed performance analysis"""
        analysis = {
            "optimal_range_analysis": {},
            "performance_bottlenecks": [],
            "recommendations": [],
        }

        # Analyze optimal range performance
        if "optimal_range_results" in self.validation_results:
            rates_data = self.validation_results["optimal_range_results"][
                "rates_tested"
            ]

            accuracies = []
            efficiencies = []

            for rate_key, rate_data in rates_data.items():
                if "accuracy_percent" in rate_data:
                    accuracies.append(rate_data["accuracy_percent"])
                if "efficiency_percent" in rate_data:
                    efficiencies.append(rate_data["efficiency_percent"])

            if accuracies and efficiencies:
                analysis["optimal_range_analysis"] = {
                    "avg_accuracy_percent": np.mean(accuracies),
                    "min_accuracy_percent": np.min(accuracies),
                    "avg_efficiency_percent": np.mean(efficiencies),
                    "min_efficiency_percent": np.min(efficiencies),
                    "consistency_score": 100
                    - (np.std(accuracies) + np.std(efficiencies)),
                }

        # Generate recommendations
        recommendations = []

        if analysis["optimal_range_analysis"].get("avg_efficiency_percent", 100) < 85:
            recommendations.append(
                {
                    "category": "Performance",
                    "priority": "HIGH",
                    "issue": "Sample rate efficiency below 85%",
                    "recommendation": "Check USB connection quality. Use USB 3.0 port for high sample rates.",
                }
            )

        if analysis["optimal_range_analysis"].get("avg_accuracy_percent", 100) < 99:
            recommendations.append(
                {
                    "category": "Accuracy",
                    "priority": "MEDIUM",
                    "issue": "Sample rate accuracy below 99%",
                    "recommendation": "Update SDRplay API to latest version. Check for system timing issues.",
                }
            )

        # Add to results
        analysis["recommendations"] = recommendations
        self.validation_results["performance_analysis"] = analysis
        self.validation_results["recommendations"] = recommendations


def main():
    """Main execution function"""
    import argparse

    parser = argparse.ArgumentParser(
        description="RSP-DX-R2 sample rate comprehensive validation"
    )
    parser.add_argument(
        "--json-report", type=str, help="Save detailed JSON report to file"
    )
    parser.add_argument("--rate", type=float, help="Test specific sample rate (MSPS)")
    parser.add_argument(
        "--stability-test",
        type=float,
        metavar="MINUTES",
        help="Run long-term stability test for specified duration",
    )
    parser.add_argument(
        "--maritime-only",
        action="store_true",
        help="Test only maritime monitoring scenarios",
    )

    args = parser.parse_args()

    validator = RSPdxR2SampleRateValidator()

    try:
        if args.rate:
            print(f"⚡ Testing specific sample rate: {args.rate} MSPS...")
            if validator.initialize_device():
                result = validator.test_sample_rate_accuracy(args.rate)
                print(
                    f"\nResults: Accuracy {result.accuracy_percent:.2f}%, "
                    f"Efficiency {result.efficiency_percent:.1f}%, "
                    f"Acceptable: {'YES' if result.acceptable else 'NO'}"
                )

                if args.json_report:
                    with open(args.json_report, "w") as f:
                        json.dump(result.__dict__, f, indent=2, default=str)

                sys.exit(0 if result.acceptable else 1)
            else:
                sys.exit(1)

        elif args.stability_test:
            print(f"⏱️ Running stability test for {args.stability_test} minutes...")
            if validator.initialize_device():
                result = validator.test_long_term_stability(4.0, args.stability_test)

                if args.json_report:
                    with open(args.json_report, "w") as f:
                        json.dump(result, f, indent=2, default=str)

                sys.exit(0 if result.get("long_term_reliability", False) else 1)
            else:
                sys.exit(1)

        elif args.maritime_only:
            print("🌊 Testing maritime scenarios only...")
            if validator.initialize_device():
                result = validator.test_maritime_scenarios()

                if args.json_report:
                    with open(args.json_report, "w") as f:
                        json.dump(result, f, indent=2, default=str)

                sys.exit(0 if result["maritime_readiness"]["malta_ready"] else 1)
            else:
                sys.exit(1)

        else:
            # Run comprehensive validation
            results = validator.run_comprehensive_validation()

            # Save JSON report if requested
            if args.json_report:
                try:
                    with open(args.json_report, "w") as f:
                        json.dump(results, f, indent=2, default=str)
                    print(
                        f"\n📄 Detailed validation report saved to: {args.json_report}"
                    )
                except Exception as e:
                    print(f"\n❌ Failed to save JSON report: {e}")

            # Determine exit code
            if results["test_summary"]["overall_status"] == "PASS":
                print("\n🎉 RSP-DX-R2 sample rate validation PASSED!")
                sys.exit(0)
            else:
                print("\n⚠️ RSP-DX-R2 sample rate validation FAILED")
                sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n⚠️ Sample rate validation interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Sample rate validation failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
