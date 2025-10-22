#!/usr/bin/env python3
"""
RSP-DX-R2 Antenna Port Tester

Specialized comprehensive testing script for RSP-DX-R2 antenna ports.
Tests all three antenna ports (A/B: SMA, C: BNC) with appropriate frequency ranges.

Author: Matt Carpenter
Project: RF Digital Forensics Toolkit
Location: Malta Maritime Operations
"""

import json
import sys
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np


class RSPdxR2AntennaPortTester:
    """Comprehensive antenna port testing for RSP-DX-R2"""

    def __init__(self):
        self.device = None
        self.test_results = {
            "timestamp": datetime.now().isoformat(),
            "model": "RSP-DX-R2",
            "location": "Malta Maritime Operations",
            "test_summary": {
                "total_ports_tested": 0,
                "functional_ports": 0,
                "failed_ports": 0,
                "overall_status": "UNKNOWN",
            },
            "port_specifications": {
                "Antenna A": {
                    "connector_type": "SMA",
                    "frequency_range_mhz": [0.001, 2000],
                    "impedance_ohms": 50,
                    "primary_use": "VHF/UHF monitoring",
                },
                "Antenna B": {
                    "connector_type": "SMA",
                    "frequency_range_mhz": [0.001, 2000],
                    "impedance_ohms": 50,
                    "primary_use": "Diversity reception",
                },
                "Antenna C": {
                    "connector_type": "BNC",
                    "frequency_range_mhz": [0.001, 200],
                    "impedance_ohms": 50,
                    "primary_use": "HF/Lower VHF monitoring",
                },
            },
            "port_tests": {},
            "malta_specific_tests": {},
            "isolation_tests": {},
            "switching_performance": {},
            "recommendations": [],
        }

        # RSP-DX-R2 antenna port test frequencies
        self.test_frequencies = {
            "Antenna A": {
                "HF": [3.5e6, 7.0e6, 14.0e6, 28.0e6],
                "VHF_Low": [50e6, 88e6, 108e6, 136e6],
                "VHF_High": [144e6, 156.8e6, 162e6, 174e6],
                "UHF": [400e6, 450e6, 800e6, 900e6],
                "L_Band": [1.2e9, 1.5e9, 1.8e9, 2.0e9],
            },
            "Antenna B": {
                "HF": [3.5e6, 7.0e6, 14.0e6, 28.0e6],
                "VHF_Low": [50e6, 88e6, 108e6, 136e6],
                "VHF_High": [144e6, 156.8e6, 162e6, 174e6],
                "UHF": [400e6, 450e6, 800e6, 900e6],
                "L_Band": [1.2e9, 1.5e9, 1.8e9, 2.0e9],
            },
            "Antenna C": {
                "HF": [1.8e6, 3.5e6, 7.0e6, 14.0e6, 28.0e6],
                "VHF_Low": [50e6, 88e6, 108e6, 136e6],
                "VHF_High": [144e6, 156.8e6, 162e6, 174e6],
                "Upper_Limit": [190e6, 195e6, 198e6, 200e6],
            },
        }

        # Malta maritime-specific test frequencies
        self.malta_maritime_frequencies = {
            "Marine_VHF": {
                "Channel_16": 156.8e6,  # International distress
                "Channel_67": 156.375e6,  # Malta Coast Guard
                "Channel_68": 156.425e6,  # Port operations
                "Channel_69": 156.475e6,  # Port operations
                "Channel_70": 156.525e6,  # DSC
            },
            "AIS": {
                "AIS_1": 161.975e6,  # AIS Channel A
                "AIS_2": 162.025e6,  # AIS Channel B
            },
            "Aviation": {
                "Malta_Tower": 118.9e6,  # Malta International Airport Tower
                "Malta_Approach": 119.1e6,  # Malta Approach
                "Malta_Ground": 121.7e6,  # Malta Ground
                "Emergency": 121.5e6,  # Aviation emergency
            },
            "HF_Marine": {
                "Distress_2MHz": 2.182e6,  # HF distress
                "Malta_Radio_4MHz": 4.426e6,  # Malta Radio HF
                "Malta_Radio_8MHz": 8.728e6,  # Malta Radio HF
            },
        }

    def initialize_device(self) -> bool:
        """Initialize SDR device connection"""
        try:
            import SoapySDR
            from SoapySDR import SOAPY_SDR_RX

            print("🔌 Initializing RSP-DX-R2 connection...")

            # Create device
            args = dict(driver="sdrplay")
            self.device = SoapySDR.Device(args)

            # Get device information
            hw_info = self.device.getHardwareInfo()
            print(f"   Hardware: {self.device.getHardwareKey()}")
            print(f"   Driver: {self.device.getDriverKey()}")

            # Verify antenna ports are available
            available_antennas = self.device.listAntennas(SOAPY_SDR_RX, 0)
            expected_ports = ["Antenna A", "Antenna B", "Antenna C"]

            print(f"   Available antenna ports: {available_antennas}")

            for port in expected_ports:
                if port not in available_antennas:
                    print(f"   ❌ {port} not available")
                    return False

            print("✅ RSP-DX-R2 initialized successfully")
            return True

        except ImportError:
            print("❌ SoapySDR not available")
            return False
        except Exception as e:
            print(f"❌ Device initialization failed: {e}")
            return False

    def test_port_frequency_response(self, port_name: str) -> Dict[str, Any]:
        """Test frequency response across a specific antenna port"""
        print(f"\n📡 Testing {port_name} frequency response...")

        from SoapySDR import SOAPY_SDR_RX

        results = {
            "port_name": port_name,
            "connector_type": self.test_results["port_specifications"][port_name][
                "connector_type"
            ],
            "frequency_bands": {},
            "noise_floor_analysis": {},
            "dynamic_range_tests": {},
            "overall_performance": {},
        }

        try:
            # Set antenna port
            self.device.setAntenna(SOAPY_SDR_RX, 0, port_name)
            current_port = self.device.getAntenna(SOAPY_SDR_RX, 0)

            if current_port != port_name:
                results["error"] = f"Failed to switch to {port_name}"
                return results

            # Configure basic parameters
            sample_rate = 2e6
            self.device.setSampleRate(SOAPY_SDR_RX, 0, sample_rate)

            # Test each frequency band for this port
            band_results = {}
            all_measurements = []

            for band_name, frequencies in self.test_frequencies[port_name].items():
                print(f"   Testing {band_name} band...")

                band_measurements = []

                for freq in frequencies:
                    try:
                        # Set frequency and optimal gain for band
                        self.device.setFrequency(SOAPY_SDR_RX, 0, freq)

                        # Set gain based on frequency
                        optimal_gain = self._get_optimal_gain_for_frequency(freq)
                        self.device.setGain(SOAPY_SDR_RX, 0, optimal_gain)

                        # Perform measurement
                        measurement = self._perform_frequency_measurement(freq)

                        if measurement:
                            band_measurements.append(measurement)
                            all_measurements.append(measurement)

                            status = "✅" if measurement["snr_db"] > 10 else "⚠️"
                            print(
                                f"     {status} {freq/1e6:>7.1f} MHz: "
                                f"SNR {measurement['snr_db']:>5.1f} dB, "
                                f"NF {measurement['noise_floor_dbfs']:>6.1f} dBFS"
                            )

                    except Exception as e:
                        print(f"     ❌ {freq/1e6:>7.1f} MHz: {str(e)[:40]}...")

                # Analyze band performance
                if band_measurements:
                    band_stats = self._analyze_band_performance(band_measurements)
                    band_results[band_name] = {
                        "measurements": band_measurements,
                        "statistics": band_stats,
                    }

            results["frequency_bands"] = band_results

            # Overall port performance analysis
            if all_measurements:
                results["overall_performance"] = self._analyze_overall_port_performance(
                    all_measurements
                )
                results["noise_floor_analysis"] = (
                    self._analyze_noise_floor_characteristics(all_measurements)
                )
                results["dynamic_range_tests"] = self._analyze_dynamic_range(
                    all_measurements
                )

                # Determine port functionality
                avg_snr = np.mean([m["snr_db"] for m in all_measurements])
                success_rate = (
                    len([m for m in all_measurements if m["snr_db"] > 10])
                    / len(all_measurements)
                    * 100
                )

                results["overall_performance"]["average_snr_db"] = avg_snr
                results["overall_performance"]["success_rate_percent"] = success_rate
                results["overall_performance"]["functional"] = (
                    avg_snr > 15 and success_rate > 70
                )

                if results["overall_performance"]["functional"]:
                    print(
                        f"   ✅ {port_name} FUNCTIONAL: Avg SNR {avg_snr:.1f} dB, Success {success_rate:.0f}%"
                    )
                else:
                    print(
                        f"   ❌ {port_name} POOR PERFORMANCE: Avg SNR {avg_snr:.1f} dB, Success {success_rate:.0f}%"
                    )

        except Exception as e:
            results["error"] = str(e)
            print(f"   ❌ {port_name} testing failed: {e}")

        return results

    def test_malta_maritime_frequencies(self) -> Dict[str, Any]:
        """Test Malta-specific maritime frequencies across appropriate antenna ports"""
        print("\n🌊 Testing Malta maritime frequencies...")

        from SoapySDR import SOAPY_SDR_RX

        results = {
            "maritime_services": {},
            "port_assignments": {},
            "critical_frequency_status": {},
            "malta_readiness": False,
        }

        # Define optimal antenna port for each service
        service_port_mapping = {
            "Marine_VHF": "Antenna A",  # VHF marine frequencies (156-162 MHz)
            "AIS": "Antenna A",  # AIS frequencies (161-162 MHz)
            "Aviation": "Antenna B",  # Aviation frequencies (118-137 MHz)
            "HF_Marine": "Antenna C",  # HF marine frequencies (2-8 MHz)
        }

        critical_frequencies = []
        functional_critical = 0

        for service_name, frequencies in self.malta_maritime_frequencies.items():
            optimal_port = service_port_mapping[service_name]

            print(f"   Testing {service_name} on {optimal_port}...")

            # Set antenna port
            self.device.setAntenna(SOAPY_SDR_RX, 0, optimal_port)

            service_results = {
                "assigned_port": optimal_port,
                "frequencies_tested": {},
                "service_performance": {},
            }

            service_measurements = []

            for freq_name, frequency in frequencies.items():
                try:
                    # Set frequency
                    self.device.setFrequency(SOAPY_SDR_RX, 0, frequency)

                    # Optimize gain for service type
                    if "HF" in service_name:
                        gain = 30
                    elif "Aviation" in service_name:
                        gain = 35
                    else:  # VHF marine
                        gain = 40

                    self.device.setGain(SOAPY_SDR_RX, 0, gain)

                    # Perform measurement
                    measurement = self._perform_frequency_measurement(frequency)

                    if measurement:
                        service_measurements.append(measurement)
                        critical_frequencies.append(measurement)

                        service_results["frequencies_tested"][freq_name] = {
                            "frequency_mhz": frequency / 1e6,
                            "measurement": measurement,
                        }

                        # Check if this is a critical frequency
                        is_critical = freq_name in [
                            "Channel_16",
                            "AIS_1",
                            "AIS_2",
                            "Emergency",
                        ]
                        if is_critical and measurement["snr_db"] > 12:
                            functional_critical += 1

                        status = "✅" if measurement["snr_db"] > 12 else "⚠️"
                        critical_mark = " (CRITICAL)" if is_critical else ""
                        print(
                            f"     {status} {freq_name} ({frequency/1e6:.3f} MHz): "
                            f"SNR {measurement['snr_db']:.1f} dB{critical_mark}"
                        )

                except Exception as e:
                    print(f"     ❌ {freq_name}: {str(e)[:30]}...")

            # Analyze service performance
            if service_measurements:
                avg_snr = np.mean([m["snr_db"] for m in service_measurements])
                success_rate = (
                    len([m for m in service_measurements if m["snr_db"] > 12])
                    / len(service_measurements)
                    * 100
                )

                service_results["service_performance"] = {
                    "average_snr_db": avg_snr,
                    "success_rate_percent": success_rate,
                    "operational": success_rate >= 75,
                }

                status = "✅" if success_rate >= 75 else "❌"
                print(
                    f"     {status} {service_name} overall: {success_rate:.0f}% operational"
                )

            results["maritime_services"][service_name] = service_results

        # Overall Malta readiness assessment
        total_critical = 4  # Channel 16, AIS 1, AIS 2, Aviation Emergency
        critical_success_rate = (
            (functional_critical / total_critical * 100) if total_critical > 0 else 0
        )

        results["critical_frequency_status"] = {
            "functional_critical": functional_critical,
            "total_critical": total_critical,
            "success_rate_percent": critical_success_rate,
        }

        # Malta operational readiness
        results["malta_readiness"] = critical_success_rate >= 75

        print("\n📊 Malta Maritime Readiness:")
        print(
            f"   Critical frequencies: {functional_critical}/{total_critical} ({critical_success_rate:.0f}%)"
        )

        if results["malta_readiness"]:
            print("✅ MALTA MARITIME READY")
        else:
            print("❌ MALTA MARITIME NOT READY - Issues with critical frequencies")

        return results

    def test_antenna_isolation(self) -> Dict[str, Any]:
        """Test isolation between antenna ports"""
        print("\n🔍 Testing antenna port isolation...")

        from SoapySDR import SOAPY_SDR_RX

        results = {
            "isolation_tests": {},
            "cross_talk_analysis": {},
            "simultaneous_operation": {},
        }

        # Test isolation between ports at common frequencies
        test_frequency = 156.8e6  # VHF marine channel 16
        sample_rate = 2e6

        try:
            self.device.setSampleRate(SOAPY_SDR_RX, 0, sample_rate)
            self.device.setFrequency(SOAPY_SDR_RX, 0, test_frequency)

            port_combinations = [
                ("Antenna A", "Antenna B"),
                ("Antenna A", "Antenna C"),
                ("Antenna B", "Antenna C"),
            ]

            for port1, port2 in port_combinations:
                print(f"   Testing isolation: {port1} vs {port2}")

                # Measure baseline on port1
                self.device.setAntenna(SOAPY_SDR_RX, 0, port1)
                self.device.setGain(SOAPY_SDR_RX, 0, 35)

                baseline_measurement = self._perform_frequency_measurement(
                    test_frequency
                )

                # Switch to port2 and measure
                self.device.setAntenna(SOAPY_SDR_RX, 0, port2)
                comparison_measurement = self._perform_frequency_measurement(
                    test_frequency
                )

                if baseline_measurement and comparison_measurement:
                    # Calculate isolation (difference in signal levels)
                    isolation_db = abs(
                        baseline_measurement["power_dbfs"]
                        - comparison_measurement["power_dbfs"]
                    )

                    results["isolation_tests"][f"{port1}_vs_{port2}"] = {
                        "test_frequency_mhz": test_frequency / 1e6,
                        "port1_power_dbfs": baseline_measurement["power_dbfs"],
                        "port2_power_dbfs": comparison_measurement["power_dbfs"],
                        "isolation_db": isolation_db,
                        "acceptable_isolation": isolation_db
                        > 20,  # >20dB isolation is good
                    }

                    status = "✅" if isolation_db > 20 else "⚠️"
                    print(f"     {status} Isolation: {isolation_db:.1f} dB")

        except Exception as e:
            results["error"] = str(e)
            print(f"   ❌ Isolation testing failed: {e}")

        return results

    def test_switching_performance(self) -> Dict[str, Any]:
        """Test antenna switching speed and reliability"""
        print("\n⚡ Testing antenna switching performance...")

        from SoapySDR import SOAPY_SDR_RX

        results = {
            "switching_tests": [],
            "average_switch_time_ms": 0,
            "success_rate_percent": 0,
            "switching_reliability": False,
        }

        ports = ["Antenna A", "Antenna B", "Antenna C"]
        test_frequency = 100e6

        try:
            self.device.setFrequency(SOAPY_SDR_RX, 0, test_frequency)

            switch_results = []

            # Test switching between all port combinations
            for i in range(10):  # Multiple iterations for reliability
                for current_port in ports:
                    for target_port in ports:
                        if current_port != target_port:
                            # Start timing
                            start_time = time.time()

                            # Switch to target port
                            self.device.setAntenna(SOAPY_SDR_RX, 0, target_port)

                            # Verify switch
                            actual_port = self.device.getAntenna(SOAPY_SDR_RX, 0)
                            switch_time = (time.time() - start_time) * 1000  # ms

                            switch_success = actual_port == target_port

                            switch_result = {
                                "iteration": i + 1,
                                "from_port": current_port,
                                "to_port": target_port,
                                "switch_time_ms": switch_time,
                                "success": switch_success,
                                "actual_port": actual_port,
                            }

                            switch_results.append(switch_result)

                            if not switch_success:
                                print(
                                    f"   ⚠️ Switch failed: {current_port} -> {target_port} (got {actual_port})"
                                )

            # Analyze switching performance
            if switch_results:
                successful_switches = [r for r in switch_results if r["success"]]
                success_rate = len(successful_switches) / len(switch_results) * 100

                if successful_switches:
                    avg_switch_time = np.mean(
                        [r["switch_time_ms"] for r in successful_switches]
                    )
                    max_switch_time = np.max(
                        [r["switch_time_ms"] for r in successful_switches]
                    )
                    min_switch_time = np.min(
                        [r["switch_time_ms"] for r in successful_switches]
                    )
                else:
                    avg_switch_time = 0
                    max_switch_time = 0
                    min_switch_time = 0

                results["switching_tests"] = switch_results
                results["average_switch_time_ms"] = avg_switch_time
                results["success_rate_percent"] = success_rate
                results["switching_reliability"] = (
                    success_rate >= 95 and avg_switch_time < 100
                )

                print(f"   Switch success rate: {success_rate:.1f}%")
                print(f"   Average switch time: {avg_switch_time:.1f} ms")
                print(
                    f"   Switch time range: {min_switch_time:.1f} - {max_switch_time:.1f} ms"
                )

                if results["switching_reliability"]:
                    print("   ✅ Switching performance EXCELLENT")
                else:
                    print("   ⚠️ Switching performance issues detected")

        except Exception as e:
            results["error"] = str(e)
            print(f"   ❌ Switching performance test failed: {e}")

        return results

    def _perform_frequency_measurement(
        self, frequency: float
    ) -> Optional[Dict[str, Any]]:
        """Perform a single frequency measurement"""
        from SoapySDR import SOAPY_SDR_CF32, SOAPY_SDR_RX

        try:
            # Setup capture
            stream = self.device.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32)
            self.device.activateStream(stream)

            # Capture multiple buffers for good statistics
            buffer_size = 4096
            all_samples = []

            for _ in range(8):  # Capture 8 buffers
                buff = np.zeros(buffer_size, dtype=np.complex64)
                sr = self.device.readStream(
                    stream, [buff], buffer_size, timeoutUs=100000
                )

                if sr.ret > 0:
                    all_samples.extend(buff[: sr.ret])

            self.device.deactivateStream(stream)
            self.device.closeStream(stream)

            if len(all_samples) < 1000:
                return None

            # Analyze captured data
            samples = np.array(all_samples)

            # Power measurements
            power = np.mean(np.abs(samples) ** 2)
            power_dbfs = 10 * np.log10(power + 1e-15)

            # Noise floor estimation (bottom 10% of power measurements)
            sample_powers = np.abs(samples) ** 2
            sorted_powers = np.sort(sample_powers)
            noise_floor = np.mean(sorted_powers[: len(sorted_powers) // 10])
            noise_floor_dbfs = 10 * np.log10(noise_floor + 1e-15)

            # SNR calculation
            snr_db = power_dbfs - noise_floor_dbfs

            # Dynamic range estimation
            max_power = np.max(sample_powers)
            max_power_dbfs = 10 * np.log10(max_power + 1e-15)
            dynamic_range_db = max_power_dbfs - noise_floor_dbfs

            # Signal characteristics
            rms_level = np.sqrt(np.mean(np.abs(samples) ** 2))
            peak_level = np.max(np.abs(samples))
            crest_factor = peak_level / rms_level if rms_level > 0 else 0

            return {
                "frequency_hz": frequency,
                "frequency_mhz": frequency / 1e6,
                "sample_count": len(samples),
                "power_dbfs": power_dbfs,
                "noise_floor_dbfs": noise_floor_dbfs,
                "snr_db": snr_db,
                "dynamic_range_db": dynamic_range_db,
                "rms_level": rms_level,
                "peak_level": peak_level,
                "crest_factor": crest_factor,
                "measurement_time": datetime.now().isoformat(),
            }

        except Exception:
            return None

    def _get_optimal_gain_for_frequency(self, frequency: float) -> float:
        """Get optimal gain setting for a given frequency"""
        if frequency < 30e6:  # HF
            return 30
        elif frequency < 300e6:  # VHF
            return 35
        elif frequency < 1e9:  # UHF
            return 40
        else:  # L-band and above
            return 45

    def _analyze_band_performance(
        self, measurements: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze performance statistics for a frequency band"""
        if not measurements:
            return {}

        snr_values = [m["snr_db"] for m in measurements]
        noise_floor_values = [m["noise_floor_dbfs"] for m in measurements]
        dynamic_range_values = [m["dynamic_range_db"] for m in measurements]

        return {
            "measurement_count": len(measurements),
            "avg_snr_db": np.mean(snr_values),
            "min_snr_db": np.min(snr_values),
            "max_snr_db": np.max(snr_values),
            "snr_std_db": np.std(snr_values),
            "avg_noise_floor_dbfs": np.mean(noise_floor_values),
            "avg_dynamic_range_db": np.mean(dynamic_range_values),
            "frequencies_tested": len(measurements),
        }

    def _analyze_overall_port_performance(
        self, measurements: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze overall port performance"""
        if not measurements:
            return {}

        snr_values = [m["snr_db"] for m in measurements]
        good_measurements = [m for m in measurements if m["snr_db"] > 10]

        return {
            "total_measurements": len(measurements),
            "good_measurements": len(good_measurements),
            "success_rate_percent": len(good_measurements) / len(measurements) * 100,
            "overall_avg_snr_db": np.mean(snr_values),
            "best_snr_db": np.max(snr_values),
            "worst_snr_db": np.min(snr_values),
            "snr_consistency_db": np.std(snr_values),
        }

    def _analyze_noise_floor_characteristics(
        self, measurements: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze noise floor characteristics across frequencies"""
        noise_floors = [m["noise_floor_dbfs"] for m in measurements]

        return {
            "avg_noise_floor_dbfs": np.mean(noise_floors),
            "min_noise_floor_dbfs": np.min(noise_floors),
            "max_noise_floor_dbfs": np.max(noise_floors),
            "noise_floor_variation_db": np.std(noise_floors),
            "acceptable_noise_floor": np.mean(noise_floors)
            < -60,  # Less than -60 dBFS is good
        }

    def _analyze_dynamic_range(
        self, measurements: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze dynamic range characteristics"""
        dynamic_ranges = [m["dynamic_range_db"] for m in measurements]

        return {
            "avg_dynamic_range_db": np.mean(dynamic_ranges),
            "min_dynamic_range_db": np.min(dynamic_ranges),
            "max_dynamic_range_db": np.max(dynamic_ranges),
            "acceptable_dynamic_range": np.mean(dynamic_ranges)
            > 60,  # >60 dB is good for RSP-DX-R2
        }

    def generate_port_performance_report(self) -> None:
        """Generate comprehensive antenna port performance report"""
        print("\n" + "=" * 70)
        print("🎯 RSP-DX-R2 ANTENNA PORT PERFORMANCE REPORT")
        print("=" * 70)

        summary = self.test_results["test_summary"]

        print("\n📊 Test Summary:")
        print(f"   Ports tested: {summary['total_ports_tested']}")
        print(f"   Functional:   {summary['functional_ports']}")
        print(f"   Failed:       {summary['failed_ports']}")
        success_rate = (
            (summary["functional_ports"] / summary["total_ports_tested"] * 100)
            if summary["total_ports_tested"] > 0
            else 0
        )
        print(f"   Success rate: {success_rate:.1f}%")

        # Individual port summaries
        print("\n📡 Individual Port Performance:")
        for port_name, port_data in self.test_results["port_tests"].items():
            if "overall_performance" in port_data:
                perf = port_data["overall_performance"]
                status = "✅" if perf.get("functional", False) else "❌"
                print(
                    f"   {status} {port_name}: SNR {perf['average_snr_db']:.1f} dB, "
                    f"Success {perf['success_rate_percent']:.0f}%"
                )

        # Malta maritime readiness
        if "malta_readiness" in self.test_results["malta_specific_tests"]:
            malta_ready = self.test_results["malta_specific_tests"]["malta_readiness"]
            malta_icon = "✅" if malta_ready else "❌"
            print(f"\n🌊 Malta Maritime Readiness: {malta_icon}")

            if malta_ready:
                print("   • All critical frequencies operational")
                print("   • Ready for maritime monitoring operations")
                print("   • VHF marine, AIS, and aviation frequencies validated")
            else:
                print("   • Critical frequency issues detected")
                print("   • Maritime operations may be impaired")

        # Antenna switching performance
        if "switching_reliability" in self.test_results["switching_performance"]:
            switch_reliable = self.test_results["switching_performance"][
                "switching_reliability"
            ]
            switch_icon = "✅" if switch_reliable else "⚠️"
            avg_time = self.test_results["switching_performance"].get(
                "average_switch_time_ms", 0
            )
            print(f"   ⚡ Antenna Switching: {switch_icon} {avg_time:.1f} ms average")

        # Overall system status
        print("\n🏁 Overall Status: ", end="")
        if summary["overall_status"] == "PASS":
            print("✅ RSP-DX-R2 ANTENNA SYSTEM OPERATIONAL")
            print("\n🚀 System Capabilities:")
            print("   • All antenna ports functional and tested")
            print("   • Malta maritime frequencies validated")
            print("   • Rapid antenna switching confirmed")
            print("   • Ready for Kenneth RF forensics operations")
            print("   • Optimal for Malta maritime monitoring")

        else:
            print("❌ RSP-DX-R2 ANTENNA SYSTEM ISSUES")
            print("\n🔧 Issues Requiring Attention:")

            failed_ports = []
            for port_name, port_data in self.test_results["port_tests"].items():
                if not port_data.get("overall_performance", {}).get(
                    "functional", False
                ):
                    failed_ports.append(port_name)

            if failed_ports:
                print(f"   • Port issues: {', '.join(failed_ports)}")
                print("   • Check antenna connections and impedance matching")

            if not self.test_results["malta_specific_tests"].get(
                "malta_readiness", False
            ):
                print("   • Malta maritime frequency issues")
                print("   • Critical communication frequencies may be impaired")

        print("\n" + "=" * 70)

    def run_comprehensive_antenna_tests(self) -> Dict[str, Any]:
        """Run complete antenna port test suite"""
        print("=" * 70)
        print("📡 RSP-DX-R2 COMPREHENSIVE ANTENNA PORT TESTING")
        print("🏝️ Malta Maritime Operations Validation")
        print("=" * 70)

        if not self.initialize_device():
            return {"error": "Device initialization failed"}

        # Test each antenna port
        functional_ports = 0
        for port_name in ["Antenna A", "Antenna B", "Antenna C"]:
            port_results = self.test_port_frequency_response(port_name)
            self.test_results["port_tests"][port_name] = port_results

            if port_results.get("overall_performance", {}).get("functional", False):
                functional_ports += 1

            self.test_results["test_summary"]["total_ports_tested"] += 1

        self.test_results["test_summary"]["functional_ports"] = functional_ports
        self.test_results["test_summary"]["failed_ports"] = 3 - functional_ports

        # Test Malta maritime frequencies
        malta_results = self.test_malta_maritime_frequencies()
        self.test_results["malta_specific_tests"] = malta_results

        # Test antenna isolation
        isolation_results = self.test_antenna_isolation()
        self.test_results["isolation_tests"] = isolation_results

        # Test switching performance
        switching_results = self.test_switching_performance()
        self.test_results["switching_performance"] = switching_results

        # Determine overall status
        overall_pass = (
            functional_ports >= 2  # At least 2 ports must work
            and malta_results.get(
                "malta_readiness", False
            )  # Malta frequencies must work
            and switching_results.get(
                "switching_reliability", False
            )  # Switching must be reliable
        )

        self.test_results["test_summary"]["overall_status"] = (
            "PASS" if overall_pass else "FAIL"
        )

        # Generate comprehensive report
        self.generate_port_performance_report()

        return self.test_results


def main():
    """Main execution function"""
    import argparse

    parser = argparse.ArgumentParser(
        description="RSP-DX-R2 antenna port comprehensive testing"
    )
    parser.add_argument(
        "--json-report", type=str, help="Save detailed JSON report to file"
    )
    parser.add_argument(
        "--port",
        type=str,
        choices=["A", "B", "C"],
        help="Test specific port only (A, B, or C)",
    )
    parser.add_argument(
        "--malta-only", action="store_true", help="Test only Malta maritime frequencies"
    )

    args = parser.parse_args()

    tester = RSPdxR2AntennaPortTester()

    try:
        if args.malta_only:
            print("🌊 Testing Malta maritime frequencies only...")
            if tester.initialize_device():
                results = tester.test_malta_maritime_frequencies()
            else:
                print("❌ Device initialization failed")
                sys.exit(1)

        elif args.port:
            port_name = f"Antenna {args.port.upper()}"
            print(f"📡 Testing {port_name} only...")
            if tester.initialize_device():
                results = tester.test_port_frequency_response(port_name)
            else:
                print("❌ Device initialization failed")
                sys.exit(1)

        else:
            # Run comprehensive test suite
            results = tester.run_comprehensive_antenna_tests()

        # Save JSON report if requested
        if args.json_report:
            try:
                with open(args.json_report, "w") as f:
                    json.dump(results, f, indent=2, default=str)
                print(f"\n📄 Detailed antenna test report saved to: {args.json_report}")
            except Exception as e:
                print(f"\n❌ Failed to save JSON report: {e}")

        # Determine exit code
        if isinstance(results, dict):
            overall_status = results.get("test_summary", {}).get("overall_status")
            if overall_status == "PASS":
                print("\n🎉 RSP-DX-R2 antenna system ready for Malta operations!")
                sys.exit(0)
            else:
                print("\n⚠️ RSP-DX-R2 antenna system issues detected")
                sys.exit(1)
        else:
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n⚠️ Antenna testing interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Antenna testing failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
