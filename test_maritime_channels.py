#!/usr/bin/env python3
"""
Focused Maritime Channel Testing Script
Tests Channel 16 (156.800 MHz) and Channel 09 (156.450 MHz) with comprehensive analysis
Validates maritime antenna performance and signal quality assessment
"""

import json
import logging
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

# Set up logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Add local imports
sys.path.insert(0, ".")
try:
    from audio_preprocessor import AudioPreprocessor
    from live_maritime_scanner import LiveMaritimeScanner
    from maritime_aviation_capture import SDRPlayCapture
except ImportError as e:
    logger.error(f"Import error: {e}")
    logger.error(
        "Make sure live_maritime_scanner.py, maritime_aviation_capture.py and audio_preprocessor.py are available"
    )


class MaritimeChannelTester:
    """Comprehensive testing for specific maritime VHF channels"""

    def __init__(self):
        self.test_channels = {
            "channel_16": {
                "freq": 156.800e6,  # MHz
                "name": "Channel 16 - Emergency/Calling",
                "priority": "critical",
                "expected_activity": "High - Continuous monitoring required by international law",
                "bandwidth": 25000,  # Hz
                "mode": "NFM",
                "legal_requirement": "Mandatory monitoring for vessels",
                "typical_users": [
                    "Coast Guard",
                    "Commercial vessels",
                    "Emergency services",
                ],
            },
            "channel_09": {
                "freq": 156.450e6,  # MHz
                "name": "Channel 09 - Calling",
                "priority": "high",
                "expected_activity": "Medium-High - Vessel-to-vessel calling",
                "bandwidth": 25000,  # Hz
                "mode": "NFM",
                "legal_requirement": "Commercial calling frequency",
                "typical_users": [
                    "Commercial vessels",
                    "Pleasure craft",
                    "Port operations",
                ],
            },
        }

        # Test configuration
        self.test_config = {
            "capture_durations": [30, 60, 120],  # Different duration tests
            "gain_settings": [20, 30, 40, 50],  # Gain optimization
            "sample_rates": [250000, 500000],  # Sample rate comparison
            "antenna_positions": ["primary", "backup"],  # If multiple antennas
            "output_dir": Path("maritime_channel_test_output"),
        }

        self.test_config["output_dir"].mkdir(exist_ok=True)

        # Initialize components
        self.sdr_capture = None
        self.maritime_scanner = None
        self.audio_preprocessor = None

        self._initialize_components()

        # Test results storage
        self.test_results = {
            "timestamp": datetime.now().isoformat(),
            "test_session_id": int(time.time()),
            "location": "Malta RF Digital Forensics Toolkit",
            "antenna": "New Maritime VHF Antenna",
            "channels": {},
            "summary": {},
        }

    def _initialize_components(self):
        """Initialize SDR and processing components"""
        try:
            self.sdr_capture = SDRPlayCapture()
            logger.info("✅ SDRPlayCapture initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize SDRPlayCapture: {e}")

        try:
            self.maritime_scanner = LiveMaritimeScanner()
            logger.info("✅ LiveMaritimeScanner initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize LiveMaritimeScanner: {e}")

        try:
            self.audio_preprocessor = AudioPreprocessor()
            logger.info("✅ AudioPreprocessor initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize AudioPreprocessor: {e}")

    def test_channel_accessibility(self, channel_id: str, channel_info: dict) -> dict:
        """Test if channel is accessible and tunable"""

        logger.info(f"🔍 Testing accessibility: {channel_info['name']}")

        test_result = {
            "channel": channel_info["name"],
            "frequency_hz": channel_info["freq"],
            "frequency_mhz": channel_info["freq"] / 1e6,
            "accessible": False,
            "test_details": {},
        }

        try:
            # Quick accessibility test using rx_sdr
            freq_hz = int(channel_info["freq"])

            cmd = [
                "timeout",
                "10",  # 10 second timeout
                "rx_sdr",
                "-d",
                "driver=sdrplay",
                "-f",
                str(freq_hz),
                "-s",
                "250000",  # 250 kHz sample rate
                "-g",
                "40",  # 40 dB gain
                "-n",
                "250000",  # 1 second worth of samples
                "/dev/null",
            ]

            start_time = time.time()
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            test_duration = time.time() - start_time

            test_result["test_details"] = {
                "command_duration_seconds": test_duration,
                "return_code": result.returncode,
                "stderr": result.stderr[:500] if result.stderr else None,
                "stdout": result.stdout[:200] if result.stdout else None,
            }

            if result.returncode == 0:
                test_result["accessible"] = True
                logger.info(f"✅ {channel_info['name']} is accessible")
            else:
                logger.warning(
                    f"⚠️ {channel_info['name']} accessibility test failed: {result.stderr}"
                )

            return test_result

        except subprocess.TimeoutExpired:
            test_result["test_details"]["error"] = "Test timeout"
            logger.warning(f"⚠️ {channel_info['name']} accessibility test timeout")
            return test_result

        except Exception as e:
            test_result["test_details"]["error"] = str(e)
            logger.error(f"❌ {channel_info['name']} accessibility test error: {e}")
            return test_result

    def capture_channel_sample(
        self, channel_id: str, channel_info: dict, duration: int = 60
    ) -> dict:
        """Capture extended sample from maritime channel"""

        logger.info(f"📡 Capturing sample: {channel_info['name']} for {duration}s")

        capture_result = {
            "channel": channel_info["name"],
            "frequency_hz": channel_info["freq"],
            "duration_seconds": duration,
            "capture_successful": False,
            "files": {},
            "signal_analysis": {},
        }

        try:
            freq_hz = int(channel_info["freq"])
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

            # Output files
            base_name = f"{channel_id}_{duration}s_{timestamp}"
            iq_file = self.test_config["output_dir"] / f"{base_name}.iq"
            wav_file = self.test_config["output_dir"] / f"{base_name}.wav"

            # Capture IQ data
            logger.info(f"Capturing {duration}s of IQ data...")
            iq_cmd = [
                "rx_sdr",
                "-d",
                "driver=sdrplay",
                "-f",
                str(freq_hz),
                "-s",
                "250000",  # 250 kHz sample rate
                "-g",
                "40",  # 40 dB gain
                "-n",
                str(250000 * duration),  # Total samples
                str(iq_file),
            ]

            start_time = time.time()
            result = subprocess.run(
                iq_cmd, capture_output=True, text=True, timeout=duration + 30
            )
            capture_duration = time.time() - start_time

            if result.returncode != 0:
                capture_result["error"] = f"IQ capture failed: {result.stderr}"
                logger.error(f"❌ IQ capture failed: {result.stderr}")
                return capture_result

            # Check IQ file
            if iq_file.exists():
                iq_size = iq_file.stat().st_size
                expected_size = 250000 * duration * 2 * 4  # Complex floats
                capture_result["files"]["iq_file"] = {
                    "path": str(iq_file),
                    "size_bytes": iq_size,
                    "expected_size_bytes": expected_size,
                    "size_ratio": iq_size / expected_size if expected_size > 0 else 0,
                }

                logger.info(f"✅ IQ file captured: {iq_size} bytes")
            else:
                capture_result["error"] = "IQ file not created"
                logger.error("❌ IQ file not created")
                return capture_result

            # Convert IQ to audio using SDRPlayCapture
            if self.sdr_capture:
                try:
                    # Use existing demodulation method
                    audio_file = self.sdr_capture.iq_to_audio_file(
                        str(iq_file), str(wav_file), freq_hz
                    )

                    if audio_file and Path(audio_file).exists():
                        wav_size = Path(audio_file).stat().st_size
                        capture_result["files"]["wav_file"] = {
                            "path": str(audio_file),
                            "size_bytes": wav_size,
                        }
                        logger.info(f"✅ WAV file created: {wav_size} bytes")

                        # Basic signal analysis
                        capture_result["signal_analysis"] = self._analyze_audio_signal(
                            Path(audio_file)
                        )

                    else:
                        logger.warning("⚠️ Audio conversion failed")

                except Exception as e:
                    logger.warning(f"⚠️ Audio conversion error: {e}")

            capture_result["capture_successful"] = True
            capture_result["actual_duration_seconds"] = capture_duration

            return capture_result

        except subprocess.TimeoutExpired:
            capture_result["error"] = "Capture timeout"
            logger.error(f"❌ Capture timeout for {channel_info['name']}")
            return capture_result

        except Exception as e:
            capture_result["error"] = str(e)
            logger.error(f"❌ Capture error for {channel_info['name']}: {e}")
            return capture_result

    def _analyze_audio_signal(self, audio_file: Path) -> dict:
        """Basic audio signal analysis"""

        analysis = {"file_analysis": {}, "signal_quality": {}}

        try:
            import soundfile as sf

            # Read audio file
            audio_data, sample_rate = sf.read(audio_file)

            # Ensure mono
            if len(audio_data.shape) > 1:
                audio_data = np.mean(audio_data, axis=1)

            # Basic statistics
            analysis["file_analysis"] = {
                "duration_seconds": len(audio_data) / sample_rate,
                "sample_rate_hz": sample_rate,
                "total_samples": len(audio_data),
                "data_type": str(audio_data.dtype),
            }

            # Signal quality metrics
            rms = np.sqrt(np.mean(audio_data**2))
            peak = np.max(np.abs(audio_data))

            analysis["signal_quality"] = {
                "rms_level": float(rms),
                "peak_level": float(peak),
                "rms_db": float(20 * np.log10(rms + 1e-10)),
                "peak_db": float(20 * np.log10(peak + 1e-10)),
                "dynamic_range_db": float(20 * np.log10(peak / (rms + 1e-10))),
                "signal_present": bool(rms > 1e-4),  # Basic signal detection
            }

            # Voice activity detection (simple)
            # Check for energy in voice frequency range
            from scipy import signal as sp_signal

            f, psd = sp_signal.periodogram(audio_data, sample_rate)

            # Voice band (300-3400 Hz)
            voice_band_mask = (f >= 300) & (f <= 3400)
            voice_band_energy = np.sum(psd[voice_band_mask])
            total_energy = np.sum(psd)

            analysis["signal_quality"]["voice_band_ratio"] = float(
                voice_band_energy / (total_energy + 1e-10)
            )
            analysis["signal_quality"]["likely_voice_activity"] = bool(
                analysis["signal_quality"]["voice_band_ratio"] > 0.1
                and analysis["signal_quality"]["rms_db"] > -40
            )

            logger.info(
                f"📊 Signal analysis: RMS={rms:.4f}, Voice={analysis['signal_quality']['likely_voice_activity']}"
            )

        except Exception as e:
            analysis["error"] = str(e)
            logger.warning(f"⚠️ Audio analysis error: {e}")

        return analysis

    def test_gain_optimization_for_channel(
        self, channel_id: str, channel_info: dict
    ) -> dict:
        """Test different gain settings for optimal maritime reception"""

        logger.info(f"⚙️ Testing gain optimization: {channel_info['name']}")

        gain_test_result = {
            "channel": channel_info["name"],
            "frequency_hz": channel_info["freq"],
            "gain_tests": {},
            "optimal_gain_db": None,
        }

        freq_hz = int(channel_info["freq"])

        for gain in self.test_config["gain_settings"]:
            logger.info(f"Testing gain: {gain} dB")

            gain_result = {
                "gain_db": gain,
                "test_successful": False,
                "signal_quality": {},
            }

            try:
                # Short test capture
                cmd = [
                    "timeout",
                    "10",
                    "rx_sdr",
                    "-d",
                    "driver=sdrplay",
                    "-f",
                    str(freq_hz),
                    "-s",
                    "250000",
                    "-g",
                    str(gain),
                    "-n",
                    "500000",  # 2 seconds of samples
                    "/dev/null",
                ]

                result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)

                if result.returncode == 0:
                    gain_result["test_successful"] = True

                    # Parse any signal strength info from stderr (if available)
                    if result.stderr:
                        gain_result["rx_sdr_output"] = result.stderr[:200]

                    logger.info(f"✅ Gain {gain} dB: Success")
                else:
                    gain_result["error"] = result.stderr
                    logger.warning(f"⚠️ Gain {gain} dB: Failed - {result.stderr}")

            except Exception as e:
                gain_result["error"] = str(e)
                logger.warning(f"⚠️ Gain {gain} dB test error: {e}")

            gain_test_result["gain_tests"][f"gain_{gain}"] = gain_result

        # Determine optimal gain
        successful_gains = [
            gain["gain_db"]
            for gain in gain_test_result["gain_tests"].values()
            if gain["test_successful"]
        ]

        if successful_gains:
            # Use highest successful gain for maritime VHF
            gain_test_result["optimal_gain_db"] = max(successful_gains)
            logger.info(
                f"✅ Optimal gain for {channel_info['name']}: {gain_test_result['optimal_gain_db']} dB"
            )
        else:
            logger.warning(f"⚠️ No successful gain settings for {channel_info['name']}")

        return gain_test_result

    def compare_channels(self) -> dict:
        """Compare signal quality between Channel 16 and Channel 09"""

        logger.info("🔀 Comparing Channel 16 vs Channel 09 signal quality")

        comparison_result = {
            "timestamp": datetime.now().isoformat(),
            "channels_compared": ["channel_16", "channel_09"],
            "comparison_metrics": {},
            "recommendations": [],
        }

        try:
            # Get test results for both channels
            ch16_results = self.test_results["channels"].get("channel_16", {})
            ch09_results = self.test_results["channels"].get("channel_09", {})

            if not ch16_results or not ch09_results:
                comparison_result["error"] = "Both channels must be tested first"
                return comparison_result

            # Compare key metrics
            metrics = ["accessibility", "signal_quality", "optimal_gain"]

            for metric in metrics:
                comparison_result["comparison_metrics"][metric] = {
                    "channel_16": self._extract_metric(ch16_results, metric),
                    "channel_09": self._extract_metric(ch09_results, metric),
                    "difference": "pending_calculation",
                }

            # Generate recommendations
            recommendations = []

            # Accessibility comparison
            ch16_accessible = ch16_results.get("accessibility", {}).get(
                "accessible", False
            )
            ch09_accessible = ch09_results.get("accessibility", {}).get(
                "accessible", False
            )

            if ch16_accessible and ch09_accessible:
                recommendations.append(
                    "Both channels accessible - excellent maritime antenna performance"
                )
            elif ch16_accessible:
                recommendations.append(
                    "Channel 16 accessible (critical) - Channel 09 needs investigation"
                )
            elif ch09_accessible:
                recommendations.append(
                    "Channel 09 accessible - Channel 16 (emergency) needs immediate attention"
                )
            else:
                recommendations.append(
                    "Neither channel accessible - check SDRplay and antenna connections"
                )

            # Signal quality comparison
            ch16_quality = (
                ch16_results.get("capture", {})
                .get("signal_analysis", {})
                .get("signal_quality", {})
            )
            ch09_quality = (
                ch09_results.get("capture", {})
                .get("signal_analysis", {})
                .get("signal_quality", {})
            )

            if ch16_quality and ch09_quality:
                ch16_rms = ch16_quality.get("rms_db", -100)
                ch09_rms = ch09_quality.get("rms_db", -100)

                if ch16_rms > ch09_rms + 3:  # 3 dB difference
                    recommendations.append(
                        f"Channel 16 has stronger signal ({ch16_rms:.1f} dB vs {ch09_rms:.1f} dB)"
                    )
                elif ch09_rms > ch16_rms + 3:
                    recommendations.append(
                        f"Channel 09 has stronger signal ({ch09_rms:.1f} dB vs {ch16_rms:.1f} dB)"
                    )
                else:
                    recommendations.append(
                        "Both channels have similar signal strength - good balance"
                    )

            comparison_result["recommendations"] = recommendations
            logger.info(
                f"📊 Channel comparison complete: {len(recommendations)} recommendations"
            )

        except Exception as e:
            comparison_result["error"] = str(e)
            logger.error(f"❌ Channel comparison error: {e}")

        return comparison_result

    def _extract_metric(self, channel_results: dict, metric: str):
        """Extract specific metric from channel results"""
        try:
            if metric == "accessibility":
                return channel_results.get("accessibility", {}).get("accessible", False)
            elif metric == "signal_quality":
                return (
                    channel_results.get("capture", {})
                    .get("signal_analysis", {})
                    .get("signal_quality", {})
                )
            elif metric == "optimal_gain":
                return channel_results.get("gain_optimization", {}).get(
                    "optimal_gain_db", None
                )
            else:
                return None
        except Exception:
            return None

    def run_comprehensive_channel_test(self) -> bool:
        """Run comprehensive testing for both maritime channels"""

        print("🌊 Maritime Channel Comprehensive Testing")
        print("=" * 60)
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("Location: Malta RF Digital Forensics Toolkit")
        print("Antenna: New Maritime VHF Antenna")
        print("Channels: Channel 16 (Emergency) & Channel 09 (Calling)")
        print("=" * 60)

        overall_success = True

        for channel_id, channel_info in self.test_channels.items():
            print(
                f"\n🔄 Testing: {channel_info['name']} ({channel_info['freq']/1e6:.3f} MHz)"
            )
            print(f"Priority: {channel_info['priority'].upper()}")
            print(f"Expected Activity: {channel_info['expected_activity']}")

            channel_results = {
                "channel_info": channel_info,
                "test_timestamp": datetime.now().isoformat(),
            }

            try:
                # Test 1: Accessibility
                print("  🔍 Testing accessibility...")
                accessibility_result = self.test_channel_accessibility(
                    channel_id, channel_info
                )
                channel_results["accessibility"] = accessibility_result

                if accessibility_result["accessible"]:
                    print("  ✅ Channel accessible")

                    # Test 2: Sample capture
                    print("  📡 Capturing 60-second sample...")
                    capture_result = self.capture_channel_sample(
                        channel_id, channel_info, duration=60
                    )
                    channel_results["capture"] = capture_result

                    if capture_result["capture_successful"]:
                        print("  ✅ Sample capture successful")

                        # Test 3: Gain optimization
                        print("  ⚙️ Optimizing gain settings...")
                        gain_result = self.test_gain_optimization_for_channel(
                            channel_id, channel_info
                        )
                        channel_results["gain_optimization"] = gain_result

                        print(f"  ✅ Optimal gain: {gain_result['optimal_gain_db']} dB")

                        # Test 4: Audio preprocessing
                        if (
                            self.audio_preprocessor
                            and "wav_file" in capture_result.get("files", {})
                        ):
                            print("  🎵 Testing audio preprocessing...")
                            try:
                                wav_path = Path(
                                    capture_result["files"]["wav_file"]["path"]
                                )
                                processed_path = (
                                    self.audio_preprocessor.process_maritime_audio(
                                        wav_path
                                    )
                                )
                                channel_results["audio_processing"] = {
                                    "original_file": str(wav_path),
                                    "processed_file": str(processed_path),
                                    "preprocessing_successful": True,
                                }
                                print("  ✅ Audio preprocessing successful")
                            except Exception as e:
                                channel_results["audio_processing"] = {
                                    "preprocessing_successful": False,
                                    "error": str(e),
                                }
                                print(f"  ⚠️ Audio preprocessing failed: {e}")

                    else:
                        print(
                            f"  ❌ Sample capture failed: {capture_result.get('error', 'Unknown error')}"
                        )
                        overall_success = False

                else:
                    print(
                        f"  ❌ Channel not accessible: {accessibility_result.get('error', 'Unknown error')}"
                    )
                    overall_success = False

            except Exception as e:
                print(f"  💥 Channel test crashed: {e}")
                channel_results["error"] = str(e)
                overall_success = False

            self.test_results["channels"][channel_id] = channel_results

        # Channel comparison
        print("\n🔀 Performing channel comparison...")
        comparison_result = self.compare_channels()
        self.test_results["comparison"] = comparison_result

        # Generate summary
        self._generate_test_summary()

        # Save results
        results_file = (
            self.test_config["output_dir"]
            / f'maritime_channel_test_results_{self.test_results["test_session_id"]}.json'
        )
        with open(results_file, "w") as f:
            json.dump(self.test_results, f, indent=2, default=str)

        # Print final results
        print("\n" + "=" * 60)
        print("📊 MARITIME CHANNEL TEST RESULTS")
        print("=" * 60)

        for channel_id, results in self.test_results["channels"].items():
            channel_name = results.get("channel_info", {}).get("name", channel_id)
            accessible = results.get("accessibility", {}).get("accessible", False)
            capture_ok = results.get("capture", {}).get("capture_successful", False)

            status = "✅ PASSED" if (accessible and capture_ok) else "❌ FAILED"
            print(f"{channel_name}: {status}")

        if "recommendations" in comparison_result:
            print("\n📋 Recommendations:")
            for rec in comparison_result["recommendations"]:
                print(f"  • {rec}")

        print(f"\n📄 Detailed results: {results_file}")
        print("=" * 60)

        return overall_success

    def _generate_test_summary(self):
        """Generate test summary"""

        summary = {
            "total_channels_tested": len(self.test_channels),
            "accessible_channels": 0,
            "successful_captures": 0,
            "overall_status": "UNKNOWN",
        }

        for channel_results in self.test_results["channels"].values():
            if channel_results.get("accessibility", {}).get("accessible", False):
                summary["accessible_channels"] += 1

            if channel_results.get("capture", {}).get("capture_successful", False):
                summary["successful_captures"] += 1

        # Determine overall status
        if summary["accessible_channels"] == summary["total_channels_tested"]:
            if summary["successful_captures"] == summary["total_channels_tested"]:
                summary["overall_status"] = "EXCELLENT"
            else:
                summary["overall_status"] = "GOOD"
        elif summary["accessible_channels"] > 0:
            summary["overall_status"] = "PARTIAL"
        else:
            summary["overall_status"] = "FAILED"

        self.test_results["summary"] = summary


def main():
    """Main execution"""

    # Check for required tools
    try:
        subprocess.run(["SoapySDRUtil", "--find"], capture_output=True, timeout=5)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("❌ SoapySDRUtil not available - install SoapySDR and SDRplay drivers")
        sys.exit(1)

    try:
        subprocess.run(["rx_sdr", "--help"], capture_output=True, timeout=5)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("❌ rx_sdr not available - install SDR tools")
        sys.exit(1)

    # Run maritime channel tests
    tester = MaritimeChannelTester()
    success = tester.run_comprehensive_channel_test()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
