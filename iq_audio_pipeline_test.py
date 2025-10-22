#!/usr/bin/env python3
"""
IQ→Audio Demodulation Pipeline Testing Script
Validates complete signal processing chain from raw IQ data to demodulated audio
Tests FM demodulation, audio quality, and real-time processing capabilities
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
        "Required modules: maritime_aviation_capture.py, live_maritime_scanner.py, audio_preprocessor.py"
    )


class IQAudioPipelineTester:
    """Comprehensive testing of IQ→Audio demodulation pipeline"""

    def __init__(self):
        self.test_frequencies = {
            "maritime_ch16": {
                "freq": 156.800e6,  # MHz
                "name": "Maritime Channel 16",
                "modulation": "NFM",
                "bandwidth": 25000,  # Hz
                "expected_deviation": 5000,  # Hz for NFM
                "audio_bandwidth": 3000,  # Hz
            },
            "fm_broadcast": {
                "freq": 95.5e6,  # MHz - Malta FM station
                "name": "FM Broadcast (Test Signal)",
                "modulation": "WFM",
                "bandwidth": 200000,  # Hz
                "expected_deviation": 75000,  # Hz for WFM
                "audio_bandwidth": 15000,  # Hz
            },
        }

        self.pipeline_config = {
            "sample_rates": [250000, 500000, 1000000],  # Hz
            "test_durations": [10, 30, 60],  # seconds
            "decimation_factors": [8, 16, 32],  # For different audio sample rates
            "gain_settings": [30, 40, 50],  # dB
            "output_dir": Path("iq_pipeline_test_output"),
        }

        self.pipeline_config["output_dir"].mkdir(exist_ok=True)

        # Test results storage
        self.test_results = {
            "timestamp": datetime.now().isoformat(),
            "test_session_id": int(time.time()),
            "location": "Malta RF Digital Forensics Toolkit",
            "pipeline_tests": {},
            "summary": {},
        }

        # Initialize components
        self.sdr_capture = None
        self.audio_preprocessor = None
        self._initialize_components()

    def _initialize_components(self):
        """Initialize pipeline components"""
        try:
            self.sdr_capture = SDRPlayCapture()
            logger.info("✅ SDRPlayCapture initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize SDRPlayCapture: {e}")

        try:
            self.audio_preprocessor = AudioPreprocessor()
            logger.info("✅ AudioPreprocessor initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize AudioPreprocessor: {e}")

    def test_iq_data_capture(
        self, frequency: float, sample_rate: int, duration: int
    ) -> dict:
        """Test raw IQ data capture with different parameters"""

        logger.info(
            f"📊 Testing IQ capture: {frequency/1e6:.3f} MHz @ {sample_rate/1e3:.0f} kHz for {duration}s"
        )

        test_result = {
            "frequency_hz": frequency,
            "sample_rate_hz": sample_rate,
            "duration_seconds": duration,
            "capture_successful": False,
            "iq_file_info": {},
            "quality_metrics": {},
        }

        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            iq_file = (
                self.pipeline_config["output_dir"]
                / f"iq_test_{frequency/1e6:.3f}MHz_{sample_rate/1e3:.0f}kHz_{duration}s_{timestamp}.iq"
            )

            # Capture IQ data
            cmd = [
                "rx_sdr",
                "-d",
                "driver=sdrplay",
                "-f",
                str(int(frequency)),
                "-s",
                str(sample_rate),
                "-g",
                "40",  # Fixed gain for consistency
                "-n",
                str(sample_rate * duration),
                str(iq_file),
            ]

            start_time = time.time()
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=duration + 30
            )
            actual_duration = time.time() - start_time

            if result.returncode != 0:
                test_result["error"] = f"IQ capture failed: {result.stderr}"
                logger.error(f"❌ IQ capture failed: {result.stderr}")
                return test_result

            # Analyze IQ file
            if iq_file.exists():
                file_size = iq_file.stat().st_size
                expected_size = sample_rate * duration * 2 * 4  # Complex float32

                test_result["iq_file_info"] = {
                    "path": str(iq_file),
                    "size_bytes": file_size,
                    "expected_size_bytes": expected_size,
                    "size_ratio": file_size / expected_size if expected_size > 0 else 0,
                    "actual_capture_duration": actual_duration,
                }

                # Basic IQ data quality check
                if file_size > expected_size * 0.9:  # Within 10% of expected
                    test_result["capture_successful"] = True

                    # Analyze IQ data quality
                    test_result["quality_metrics"] = self._analyze_iq_data(
                        iq_file, sample_rate
                    )

                    logger.info(f"✅ IQ capture successful: {file_size} bytes")
                else:
                    test_result["error"] = (
                        f"IQ file too small: {file_size} < {expected_size * 0.9}"
                    )
                    logger.error(f"❌ IQ file too small: {file_size} bytes")

            else:
                test_result["error"] = "IQ file not created"
                logger.error("❌ IQ file not created")

        except subprocess.TimeoutExpired:
            test_result["error"] = "IQ capture timeout"
            logger.error("❌ IQ capture timeout")
        except Exception as e:
            test_result["error"] = str(e)
            logger.error(f"❌ IQ capture error: {e}")

        return test_result

    def _analyze_iq_data(self, iq_file: Path, sample_rate: int) -> dict:
        """Analyze IQ data quality and characteristics"""

        analysis = {
            "data_format": "complex64",
            "signal_statistics": {},
            "spectrum_analysis": {},
            "dc_offset": {},
            "dynamic_range": {},
        }

        try:
            # Read first chunk of IQ data
            chunk_size = min(sample_rate, 1048576)  # 1M samples max
            with open(iq_file, "rb") as f:
                raw_data = f.read(chunk_size * 8)  # 8 bytes per complex sample

            if len(raw_data) < 8:
                analysis["error"] = "Insufficient IQ data"
                return analysis

            # Convert to complex array
            iq_samples = np.frombuffer(raw_data, dtype=np.complex64)

            # Signal statistics
            i_data = iq_samples.real
            q_data = iq_samples.imag

            analysis["signal_statistics"] = {
                "samples_analyzed": len(iq_samples),
                "i_mean": float(np.mean(i_data)),
                "i_std": float(np.std(i_data)),
                "q_mean": float(np.mean(q_data)),
                "q_std": float(np.std(q_data)),
                "magnitude_mean": float(np.mean(np.abs(iq_samples))),
                "magnitude_std": float(np.std(np.abs(iq_samples))),
            }

            # DC offset detection
            dc_offset_i = abs(np.mean(i_data))
            dc_offset_q = abs(np.mean(q_data))

            analysis["dc_offset"] = {
                "i_offset": float(dc_offset_i),
                "q_offset": float(dc_offset_q),
                "magnitude_offset": float(np.sqrt(dc_offset_i**2 + dc_offset_q**2)),
                "significant_dc_offset": bool(dc_offset_i > 0.1 or dc_offset_q > 0.1),
            }

            # Dynamic range
            magnitude = np.abs(iq_samples)
            peak = np.max(magnitude)
            rms = np.sqrt(np.mean(magnitude**2))

            analysis["dynamic_range"] = {
                "peak": float(peak),
                "rms": float(rms),
                "peak_to_rms_db": float(20 * np.log10(peak / (rms + 1e-10))),
                "snr_estimate_db": float(
                    20 * np.log10(rms / (np.std(magnitude) + 1e-10))
                ),
            }

            # Basic spectrum analysis
            # Take FFT of a smaller chunk for speed
            fft_samples = min(8192, len(iq_samples))
            fft_data = iq_samples[:fft_samples]

            spectrum = np.fft.fft(fft_data)
            spectrum_mag = np.abs(spectrum)
            spectrum_db = 20 * np.log10(spectrum_mag + 1e-10)

            # Find peak in spectrum
            peak_bin = np.argmax(spectrum_mag)
            peak_freq_offset = (peak_bin - fft_samples // 2) * sample_rate / fft_samples

            analysis["spectrum_analysis"] = {
                "fft_size": fft_samples,
                "peak_frequency_offset_hz": float(peak_freq_offset),
                "peak_magnitude_db": float(spectrum_db[peak_bin]),
                "spectrum_mean_db": float(np.mean(spectrum_db)),
                "spectrum_std_db": float(np.std(spectrum_db)),
            }

            logger.info(
                f"📊 IQ analysis: DC offset={analysis['dc_offset']['significant_dc_offset']}, Peak freq offset={peak_freq_offset:.0f} Hz"
            )

        except Exception as e:
            analysis["error"] = str(e)
            logger.warning(f"⚠️ IQ analysis error: {e}")

        return analysis

    def test_fm_demodulation(
        self, iq_file: Path, frequency_info: dict, output_audio: Path
    ) -> dict:
        """Test FM demodulation process"""

        logger.info(f"🎵 Testing FM demodulation: {frequency_info['name']}")

        demod_result = {
            "input_iq_file": str(iq_file),
            "output_audio_file": str(output_audio),
            "modulation_type": frequency_info["modulation"],
            "demodulation_successful": False,
            "audio_analysis": {},
            "demodulation_quality": {},
        }

        try:
            # Use SDRplay capture system for demodulation
            if not self.sdr_capture:
                demod_result["error"] = "SDRPlayCapture not available"
                return demod_result

            # Call existing demodulation method
            result_file = self.sdr_capture.iq_to_audio_file(
                str(iq_file), str(output_audio)
            )

            if result_file and Path(result_file).exists():
                demod_result["demodulation_successful"] = True
                demod_result["actual_output_file"] = str(result_file)

                # Analyze demodulated audio
                demod_result["audio_analysis"] = self._analyze_demodulated_audio(
                    Path(result_file), frequency_info
                )

                # Calculate demodulation quality metrics
                demod_result["demodulation_quality"] = (
                    self._assess_demodulation_quality(Path(result_file), frequency_info)
                )

                logger.info(f"✅ FM demodulation successful: {result_file}")

            else:
                demod_result["error"] = "Demodulation failed - no audio file created"
                logger.error("❌ FM demodulation failed")

        except Exception as e:
            demod_result["error"] = str(e)
            logger.error(f"❌ FM demodulation error: {e}")

        return demod_result

    def _analyze_demodulated_audio(
        self, audio_file: Path, frequency_info: dict
    ) -> dict:
        """Analyze demodulated audio characteristics"""

        analysis = {
            "file_properties": {},
            "signal_characteristics": {},
            "frequency_content": {},
        }

        try:
            import soundfile as sf

            # Read audio file
            audio_data, sample_rate = sf.read(audio_file)

            # Ensure mono
            if len(audio_data.shape) > 1:
                audio_data = np.mean(audio_data, axis=1)

            # File properties
            analysis["file_properties"] = {
                "sample_rate_hz": sample_rate,
                "duration_seconds": len(audio_data) / sample_rate,
                "total_samples": len(audio_data),
                "data_type": str(audio_data.dtype),
            }

            # Signal characteristics
            rms = np.sqrt(np.mean(audio_data**2))
            peak = np.max(np.abs(audio_data))

            analysis["signal_characteristics"] = {
                "rms_level": float(rms),
                "peak_level": float(peak),
                "rms_db": float(20 * np.log10(rms + 1e-10)),
                "peak_db": float(20 * np.log10(peak + 1e-10)),
                "crest_factor_db": float(20 * np.log10(peak / (rms + 1e-10))),
                "has_signal": bool(rms > 1e-5),
            }

            # Frequency content analysis
            # FFT of first few seconds
            analysis_duration = min(5, len(audio_data) / sample_rate)  # 5 seconds max
            analysis_samples = int(analysis_duration * sample_rate)

            if analysis_samples > 1024:
                audio_chunk = audio_data[:analysis_samples]

                # Compute spectrum
                spectrum = np.fft.fft(audio_chunk)
                freqs = np.fft.fftfreq(len(audio_chunk), 1 / sample_rate)

                # Only positive frequencies
                pos_freqs = freqs[: len(freqs) // 2]
                pos_spectrum = np.abs(spectrum[: len(spectrum) // 2])

                # Voice band analysis (300-3400 Hz for maritime VHF)
                if frequency_info.get("modulation") == "NFM":
                    voice_mask = (pos_freqs >= 300) & (pos_freqs <= 3400)
                    voice_energy = np.sum(pos_spectrum[voice_mask] ** 2)
                    total_energy = np.sum(pos_spectrum**2)

                    analysis["frequency_content"] = {
                        "voice_band_energy_ratio": float(
                            voice_energy / (total_energy + 1e-10)
                        ),
                        "likely_voice_present": bool(
                            voice_energy / (total_energy + 1e-10) > 0.1
                        ),
                        "dominant_frequency_hz": float(
                            pos_freqs[np.argmax(pos_spectrum)]
                        ),
                        "frequency_range_analyzed": "300-3400 Hz (voice band)",
                    }

                # Music/broadcast analysis (for FM broadcast)
                elif frequency_info.get("modulation") == "WFM":
                    # Full audio spectrum for broadcast
                    music_mask = (pos_freqs >= 20) & (pos_freqs <= 15000)
                    music_energy = np.sum(pos_spectrum[music_mask] ** 2)
                    total_energy = np.sum(pos_spectrum**2)

                    analysis["frequency_content"] = {
                        "audio_band_energy_ratio": float(
                            music_energy / (total_energy + 1e-10)
                        ),
                        "likely_audio_content": bool(
                            music_energy / (total_energy + 1e-10) > 0.3
                        ),
                        "dominant_frequency_hz": float(
                            pos_freqs[np.argmax(pos_spectrum)]
                        ),
                        "frequency_range_analyzed": "20-15000 Hz (audio band)",
                    }

            logger.info(
                f"🎵 Audio analysis: RMS={rms:.4f}, Signal present={analysis['signal_characteristics']['has_signal']}"
            )

        except Exception as e:
            analysis["error"] = str(e)
            logger.warning(f"⚠️ Audio analysis error: {e}")

        return analysis

    def _assess_demodulation_quality(
        self, audio_file: Path, frequency_info: dict
    ) -> dict:
        """Assess quality of FM demodulation"""

        quality = {"overall_score": 0, "quality_factors": {}, "recommendations": []}

        try:
            import soundfile as sf

            audio_data, sample_rate = sf.read(audio_file)

            # Ensure mono
            if len(audio_data.shape) > 1:
                audio_data = np.mean(audio_data, axis=1)

            # Quality factor 1: Signal presence
            rms = np.sqrt(np.mean(audio_data**2))
            signal_present = rms > 1e-5

            quality["quality_factors"]["signal_presence"] = {
                "score": 10 if signal_present else 0,
                "rms_level": float(rms),
                "threshold": 1e-5,
            }

            # Quality factor 2: Dynamic range
            peak = np.max(np.abs(audio_data))
            crest_factor = peak / (rms + 1e-10)

            # Good audio should have reasonable crest factor (3-20)
            crest_score = (
                10 if 3 <= crest_factor <= 20 else 5 if crest_factor > 20 else 0
            )

            quality["quality_factors"]["dynamic_range"] = {
                "score": crest_score,
                "crest_factor": float(crest_factor),
                "peak_level": float(peak),
            }

            # Quality factor 3: Frequency content
            if len(audio_data) > sample_rate:  # At least 1 second
                spectrum = np.fft.fft(audio_data[:sample_rate])
                freqs = np.fft.fftfreq(sample_rate, 1 / sample_rate)
                pos_freqs = freqs[: len(freqs) // 2]
                pos_spectrum = np.abs(spectrum[: len(spectrum) // 2])

                # Check for appropriate frequency content based on modulation type
                if frequency_info.get("modulation") == "NFM":
                    # Voice band should dominate for maritime VHF
                    voice_mask = (pos_freqs >= 300) & (pos_freqs <= 3400)
                    voice_energy = np.sum(pos_spectrum[voice_mask] ** 2)
                    total_energy = np.sum(pos_spectrum**2)
                    voice_ratio = voice_energy / (total_energy + 1e-10)

                    freq_score = 10 if voice_ratio > 0.3 else int(voice_ratio * 33)

                    quality["quality_factors"]["frequency_content"] = {
                        "score": freq_score,
                        "voice_band_ratio": float(voice_ratio),
                        "content_type": "voice_optimized",
                    }

                elif frequency_info.get("modulation") == "WFM":
                    # Full audio spectrum for broadcast
                    audio_mask = (pos_freqs >= 20) & (pos_freqs <= 15000)
                    audio_energy = np.sum(pos_spectrum[audio_mask] ** 2)
                    total_energy = np.sum(pos_spectrum**2)
                    audio_ratio = audio_energy / (total_energy + 1e-10)

                    freq_score = 10 if audio_ratio > 0.5 else int(audio_ratio * 20)

                    quality["quality_factors"]["frequency_content"] = {
                        "score": freq_score,
                        "audio_band_ratio": float(audio_ratio),
                        "content_type": "broadcast_audio",
                    }

            # Calculate overall score
            scores = [factor["score"] for factor in quality["quality_factors"].values()]
            quality["overall_score"] = int(np.mean(scores))

            # Generate recommendations
            if quality["overall_score"] >= 8:
                quality["recommendations"].append("Excellent demodulation quality")
            elif quality["overall_score"] >= 6:
                quality["recommendations"].append("Good demodulation quality")
            elif quality["overall_score"] >= 4:
                quality["recommendations"].append(
                    "Fair demodulation - check antenna and gain settings"
                )
            else:
                quality["recommendations"].append(
                    "Poor demodulation - investigate RF chain issues"
                )

            if not signal_present:
                quality["recommendations"].append(
                    "No signal detected - check frequency and antenna"
                )

            if quality["quality_factors"].get("dynamic_range", {}).get("score", 0) < 5:
                quality["recommendations"].append(
                    "Poor dynamic range - adjust gain or check for saturation"
                )

            logger.info(f"🏆 Demodulation quality: {quality['overall_score']}/10")

        except Exception as e:
            quality["error"] = str(e)
            logger.warning(f"⚠️ Quality assessment error: {e}")

        return quality

    def test_real_time_processing(self, frequency: float, duration: int = 30) -> dict:
        """Test real-time IQ→audio processing capabilities"""

        logger.info(
            f"⚡ Testing real-time processing: {frequency/1e6:.3f} MHz for {duration}s"
        )

        realtime_result = {
            "frequency_hz": frequency,
            "test_duration_seconds": duration,
            "real_time_capable": False,
            "processing_stats": {},
            "latency_metrics": {},
        }

        try:
            # This is a simulation of real-time processing
            # In practice, you'd use streaming I/O

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            temp_iq = (
                self.pipeline_config["output_dir"] / f"realtime_test_iq_{timestamp}.iq"
            )
            temp_audio = (
                self.pipeline_config["output_dir"]
                / f"realtime_test_audio_{timestamp}.wav"
            )

            # Capture IQ data
            logger.info("Capturing IQ data for real-time test...")
            start_time = time.time()

            cmd = [
                "rx_sdr",
                "-d",
                "driver=sdrplay",
                "-f",
                str(int(frequency)),
                "-s",
                "250000",  # 250 kHz
                "-g",
                "40",
                "-n",
                str(250000 * duration),
                str(temp_iq),
            ]

            capture_result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=duration + 30
            )
            capture_time = time.time() - start_time

            if capture_result.returncode != 0:
                realtime_result["error"] = (
                    f"Real-time capture failed: {capture_result.stderr}"
                )
                return realtime_result

            # Process to audio
            logger.info("Processing IQ to audio...")
            process_start = time.time()

            if self.sdr_capture:
                audio_result = self.sdr_capture.iq_to_audio_file(
                    str(temp_iq), str(temp_audio)
                )
                process_time = time.time() - process_start

                if audio_result and Path(audio_result).exists():
                    total_time = capture_time + process_time

                    realtime_result["processing_stats"] = {
                        "capture_time_seconds": capture_time,
                        "demodulation_time_seconds": process_time,
                        "total_processing_time_seconds": total_time,
                        "real_time_ratio": total_time
                        / duration,  # <1.0 means faster than real-time
                        "throughput_factor": (
                            duration / total_time if total_time > 0 else 0
                        ),
                    }

                    # Check if processing was faster than real-time
                    if total_time < duration * 1.1:  # Allow 10% overhead
                        realtime_result["real_time_capable"] = True
                        logger.info(
                            f"✅ Real-time capable: {duration}s processed in {total_time:.1f}s"
                        )
                    else:
                        logger.warning(
                            f"⚠️ Not real-time: {duration}s took {total_time:.1f}s to process"
                        )

                    # Latency simulation (chunk processing)
                    chunk_size = 250000  # 1 second chunks
                    estimated_latency = process_time * (
                        chunk_size / (250000 * duration)
                    )

                    realtime_result["latency_metrics"] = {
                        "estimated_chunk_latency_ms": estimated_latency * 1000,
                        "chunk_size_samples": chunk_size,
                        "processing_delay_acceptable": estimated_latency
                        < 0.1,  # <100ms latency
                    }

                else:
                    realtime_result["error"] = (
                        "Real-time processing failed - no audio output"
                    )

            else:
                realtime_result["error"] = (
                    "SDRPlayCapture not available for real-time test"
                )

            # Cleanup
            for temp_file in [temp_iq, temp_audio]:
                if temp_file.exists():
                    temp_file.unlink()

        except subprocess.TimeoutExpired:
            realtime_result["error"] = "Real-time test timeout"
            logger.error("❌ Real-time test timeout")
        except Exception as e:
            realtime_result["error"] = str(e)
            logger.error(f"❌ Real-time test error: {e}")

        return realtime_result

    def run_comprehensive_pipeline_test(self) -> bool:
        """Run comprehensive IQ→audio pipeline testing"""

        print("📊 IQ→Audio Demodulation Pipeline Testing")
        print("=" * 60)
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("Location: Malta RF Digital Forensics Toolkit")
        print("Purpose: Validate complete IQ→audio signal processing chain")
        print("=" * 60)

        overall_success = True

        # Test 1: IQ Data Capture Validation
        print("\n🔄 Phase 1: IQ Data Capture Validation")
        iq_tests = []

        for freq_id, freq_info in self.test_frequencies.items():
            for sample_rate in [250000, 500000]:  # Test key sample rates
                test_result = self.test_iq_data_capture(
                    freq_info["freq"], sample_rate, 15
                )
                iq_tests.append(test_result)

                if test_result["capture_successful"]:
                    print(
                        f"  ✅ {freq_info['name']}: {sample_rate/1e3:.0f} kHz sample rate"
                    )
                else:
                    print(f"  ❌ {freq_info['name']}: {sample_rate/1e3:.0f} kHz failed")
                    overall_success = False

        self.test_results["pipeline_tests"]["iq_capture"] = iq_tests

        # Test 2: FM Demodulation Testing
        print("\n🔄 Phase 2: FM Demodulation Testing")
        demod_tests = []

        # Use successful IQ captures for demodulation testing
        successful_iq_tests = [t for t in iq_tests if t["capture_successful"]]

        for iq_test in successful_iq_tests[:4]:  # Test first 4 successful captures
            iq_file = Path(iq_test["iq_file_info"]["path"])
            if iq_file.exists():
                # Find matching frequency info
                freq_info = None
                for freq_id, finfo in self.test_frequencies.items():
                    if (
                        abs(finfo["freq"] - iq_test["frequency_hz"]) < 1000
                    ):  # 1 kHz tolerance
                        freq_info = finfo
                        break

                if freq_info:
                    audio_file = iq_file.with_suffix(".wav")
                    demod_result = self.test_fm_demodulation(
                        iq_file, freq_info, audio_file
                    )
                    demod_tests.append(demod_result)

                    if demod_result["demodulation_successful"]:
                        quality_score = demod_result.get(
                            "demodulation_quality", {}
                        ).get("overall_score", 0)
                        print(
                            f"  ✅ {freq_info['name']}: Demod quality {quality_score}/10"
                        )
                    else:
                        print(f"  ❌ {freq_info['name']}: Demodulation failed")
                        overall_success = False

        self.test_results["pipeline_tests"]["fm_demodulation"] = demod_tests

        # Test 3: Real-time Processing Capability
        print("\n🔄 Phase 3: Real-time Processing Test")
        realtime_tests = []

        for freq_info in [self.test_frequencies["maritime_ch16"]]:  # Test key frequency
            realtime_result = self.test_real_time_processing(freq_info["freq"], 30)
            realtime_tests.append(realtime_result)

            if realtime_result["real_time_capable"]:
                throughput = realtime_result.get("processing_stats", {}).get(
                    "throughput_factor", 0
                )
                print(
                    f"  ✅ {freq_info['name']}: Real-time capable ({throughput:.1f}x throughput)"
                )
            else:
                print(f"  ⚠️ {freq_info['name']}: Not real-time capable")

        self.test_results["pipeline_tests"]["real_time"] = realtime_tests

        # Test 4: Audio Quality Assessment
        print("\n🔄 Phase 4: Audio Quality Assessment")
        successful_demods = [d for d in demod_tests if d["demodulation_successful"]]

        audio_quality_summary = {
            "total_audio_files": len(successful_demods),
            "high_quality_files": 0,
            "medium_quality_files": 0,
            "low_quality_files": 0,
        }

        for demod in successful_demods:
            quality_score = demod.get("demodulation_quality", {}).get(
                "overall_score", 0
            )
            if quality_score >= 8:
                audio_quality_summary["high_quality_files"] += 1
            elif quality_score >= 5:
                audio_quality_summary["medium_quality_files"] += 1
            else:
                audio_quality_summary["low_quality_files"] += 1

        self.test_results["pipeline_tests"][
            "audio_quality_summary"
        ] = audio_quality_summary

        print(
            f"  📊 Audio Quality: {audio_quality_summary['high_quality_files']} excellent, "
            f"{audio_quality_summary['medium_quality_files']} good, "
            f"{audio_quality_summary['low_quality_files']} poor"
        )

        # Generate summary
        self._generate_pipeline_summary()

        # Save results
        results_file = (
            self.pipeline_config["output_dir"]
            / f'iq_pipeline_test_results_{self.test_results["test_session_id"]}.json'
        )
        with open(results_file, "w") as f:
            json.dump(self.test_results, f, indent=2, default=str)

        # Print final results
        print("\n" + "=" * 60)
        print("📊 IQ→AUDIO PIPELINE TEST RESULTS")
        print("=" * 60)

        summary = self.test_results["summary"]
        print(
            f"IQ Capture Tests: {summary['successful_iq_captures']}/{summary['total_iq_tests']}"
        )
        print(
            f"Demodulation Tests: {summary['successful_demodulations']}/{summary['total_demodulation_tests']}"
        )
        print(
            f"Real-time Capable: {summary['real_time_capable_count']}/{summary['total_real_time_tests']}"
        )
        print(f"Overall Pipeline Status: {summary['overall_status']}")

        print(f"\n📄 Detailed results: {results_file}")
        print("=" * 60)

        return overall_success

    def _generate_pipeline_summary(self):
        """Generate test summary"""

        summary = {
            "total_iq_tests": 0,
            "successful_iq_captures": 0,
            "total_demodulation_tests": 0,
            "successful_demodulations": 0,
            "total_real_time_tests": 0,
            "real_time_capable_count": 0,
            "overall_status": "UNKNOWN",
        }

        # IQ capture summary
        if "iq_capture" in self.test_results["pipeline_tests"]:
            iq_tests = self.test_results["pipeline_tests"]["iq_capture"]
            summary["total_iq_tests"] = len(iq_tests)
            summary["successful_iq_captures"] = sum(
                1 for t in iq_tests if t["capture_successful"]
            )

        # Demodulation summary
        if "fm_demodulation" in self.test_results["pipeline_tests"]:
            demod_tests = self.test_results["pipeline_tests"]["fm_demodulation"]
            summary["total_demodulation_tests"] = len(demod_tests)
            summary["successful_demodulations"] = sum(
                1 for t in demod_tests if t["demodulation_successful"]
            )

        # Real-time summary
        if "real_time" in self.test_results["pipeline_tests"]:
            rt_tests = self.test_results["pipeline_tests"]["real_time"]
            summary["total_real_time_tests"] = len(rt_tests)
            summary["real_time_capable_count"] = sum(
                1 for t in rt_tests if t["real_time_capable"]
            )

        # Overall status
        if (
            summary["successful_iq_captures"] > 0
            and summary["successful_demodulations"] > 0
        ):
            if summary["real_time_capable_count"] > 0:
                summary["overall_status"] = "EXCELLENT"
            else:
                summary["overall_status"] = "GOOD"
        elif summary["successful_iq_captures"] > 0:
            summary["overall_status"] = "PARTIAL"
        else:
            summary["overall_status"] = "FAILED"

        self.test_results["summary"] = summary


def main():
    """Main execution"""

    # Check for required tools
    required_tools = ["SoapySDRUtil", "rx_sdr"]
    for tool in required_tools:
        try:
            subprocess.run([tool, "--help"], capture_output=True, timeout=5)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            print(f"❌ {tool} not available - install SDR tools")
            sys.exit(1)

    # Run pipeline tests
    tester = IQAudioPipelineTester()
    success = tester.run_comprehensive_pipeline_test()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
