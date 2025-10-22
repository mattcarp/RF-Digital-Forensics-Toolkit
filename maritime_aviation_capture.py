#!/usr/bin/env python3
"""
Live Maritime & Aviation RF Capture with ElevenLabs Voice Isolation
Captures real RF communications and processes through the pipeline
"""

import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, "src")

# Import with fallback handling
try:
    from audio_preprocessor import AudioPreprocessor
except ImportError:
    # Fallback to src directory
    try:
        from src.audio_processor import RFAudioProcessor as AudioPreprocessor
    except ImportError:
        AudioPreprocessor = None

try:
    from elevenlabs_rf_processor import ElevenLabsRFProcessor
except ImportError:
    try:
        from src.elevenlabs_rf_processor import ElevenLabsRFProcessor
    except ImportError:
        ElevenLabsRFProcessor = None


class SDRPlayCapture:
    """Interface for SDRplay RSPdx/RSPduo via SoapySDR"""

    def __init__(self):
        self.sample_rate = 250000  # 250 kHz bandwidth
        self.is_capturing = False
        self.capture_process = None

    def test_soapy_sdrplay(self):
        """Test if SoapySDR can see the SDRplay"""
        try:
            result = subprocess.run(
                ["SoapySDRUtil", "--find"], capture_output=True, text=True
            )
            if "sdrplay" in result.stdout.lower():
                print("✅ SDRplay detected via SoapySDR")
                return True
            else:
                print("❌ SDRplay not found via SoapySDR")
                print("Available devices:")
                print(result.stdout)
                return False
        except FileNotFoundError:
            print("❌ SoapySDRUtil not found. Install SoapySDR and SDRplay module.")
            return False

    def capture_frequency(
        self, frequency_hz, duration_s=30, gain=40, output_dir=None, file_prefix=None
    ):
        """Capture RF from specific frequency"""
        if not self.test_soapy_sdrplay():
            return None

        # Handle output directory
        if output_dir is None:
            output_dir = Path.cwd()
        else:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        freq_mhz = frequency_hz / 1e6

        # Compose filename with prefix
        prefix = file_prefix or "rf_capture"
        output_file = f"{prefix}_{freq_mhz:.3f}MHz_{timestamp}.wav"
        full_output_path = output_dir / output_file

        print(f"📡 Capturing {freq_mhz:.3f} MHz for {duration_s}s...")
        print(f"   Sample rate: {self.sample_rate/1000:.0f} kHz")
        print(f"   Gain: {gain} dB")
        print(f"   Output: {full_output_path}")

        # Use rx_sdr (part of SoapySDR tools) to capture IQ data
        iq_temp_file = f'/tmp/{output_file.replace(".wav", ".iq")}'
        cmd = [
            "rx_sdr",
            "-d",
            "driver=sdrplay",
            "-s",
            str(self.sample_rate),
            "-f",
            str(frequency_hz),
            "-g",
            str(gain),
            "-F",
            "CF32",
            "-n",
            str(int(self.sample_rate * duration_s)),
            iq_temp_file,
        ]

        try:
            print(f"   Command: {' '.join(cmd)}")
            self.capture_process = subprocess.run(cmd, timeout=duration_s + 10)

            if self.capture_process.returncode == 0:
                wav_file = self._convert_iq_to_audio(
                    iq_temp_file, str(full_output_path), frequency_hz
                )
                return wav_file
            else:
                print(
                    f"❌ Capture failed with return code {self.capture_process.returncode}"
                )
                return None

        except subprocess.TimeoutExpired:
            print("❌ Capture timed out")
            return None
        except Exception as e:
            print(f"❌ Capture error: {e}")
            return None

    def iq_to_audio_file(self, iq_file: str, wav_file: str, center_freq: int):
        return self._convert_iq_to_audio(iq_file, wav_file, center_freq)

    def _convert_iq_to_audio(self, iq_file, wav_file, center_freq):
        """Convert IQ data to demodulated audio"""
        print("🔄 Converting IQ to audio...")

        try:
            # Load IQ data (complex float32)
            iq_data = np.fromfile(iq_file, dtype=np.complex64)

            if len(iq_data) == 0:
                print("❌ No IQ data captured")
                return None

            print(f"   Loaded {len(iq_data)} IQ samples")

            # Simple FM demodulation for voice communications
            # Calculate instantaneous phase
            phase = np.unwrap(np.angle(iq_data))

            # Differentiate to get instantaneous frequency
            audio_data = np.diff(phase)

            # Resample to exactly 48000 Hz using proper signal processing
            target_sr = 48000
            if self.sample_rate != target_sr:
                # Calculate resampling parameters
                up_factor = target_sr // 1000  # 48
                down_factor = self.sample_rate // 1000  # 250
                audio_data = signal.resample_poly(
                    audio_data, up=up_factor, down=down_factor
                )
                audio_sr = target_sr
            else:
                audio_sr = self.sample_rate

            # Normalize audio
            if len(audio_data) > 0:
                audio_data = audio_data / np.max(np.abs(audio_data)) * 0.8

                # Save as WAV
                sf.write(wav_file, audio_data, audio_sr)
                print(
                    f"   ✅ Audio saved: {wav_file} ({len(audio_data)} samples @ {audio_sr}Hz)"
                )

                # Clean up IQ file
                os.remove(iq_file)

                return Path(wav_file)
            else:
                print("❌ No audio data generated")
                return None

        except Exception as e:
            print(f"❌ IQ conversion failed: {e}")
            return None

    def validate_hardware_setup(self):
        """Validate SDRplay hardware setup and connection"""
        try:
            # Check if SoapySDRUtil is available
            result = subprocess.run(
                ["SoapySDRUtil", "--find"], capture_output=True, text=True, timeout=10
            )

            if result.returncode != 0:
                return False, "SoapySDRUtil failed to execute"

            if "sdrplay" not in result.stdout.lower():
                return (
                    False,
                    f"SDRplay not detected. Available devices: {result.stdout}",
                )

            # Check for specific SDRplay device info
            probe_result = subprocess.run(
                ["SoapySDRUtil", '--probe="driver=sdrplay"'],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if probe_result.returncode != 0:
                return False, "Failed to probe SDRplay device"

            return True, "SDRplay hardware validation successful"

        except subprocess.TimeoutExpired:
            return False, "Hardware validation timed out"
        except FileNotFoundError:
            return False, "SoapySDRUtil not found. Install SoapySDR and SDRplay module."
        except Exception as e:
            return False, f"Hardware validation error: {e}"

    def quick_capture(
        self, frequency_hz, duration_s=8, gain=40, output_dir=None, file_prefix=None
    ):
        """Quick capture wrapper - shorter duration for scanning"""
        return self.capture_frequency(
            frequency_hz, duration_s, gain, output_dir, file_prefix
        )

    def extended_capture(
        self, frequency_hz, duration_s=60, gain=40, output_dir=None, file_prefix=None
    ):
        """Extended capture wrapper - longer duration for detailed analysis"""
        return self.capture_frequency(
            frequency_hz, duration_s, gain, output_dir, file_prefix
        )

    def batch_capture(
        self, frequency_list, duration_s=8, gain=40, output_dir=None, file_prefix=None
    ):
        """Batch capture multiple frequencies and return paths and metadata"""
        results = []

        for i, freq_data in enumerate(frequency_list):
            if isinstance(freq_data, dict):
                freq_hz = freq_data.get("frequency")
                freq_name = freq_data.get("name", f"freq_{i}")
            else:
                freq_hz = freq_data
                freq_name = f"freq_{i}"

            if freq_hz is None:
                results.append(
                    {
                        "name": freq_name,
                        "frequency": None,
                        "file_path": None,
                        "success": False,
                        "error": "Invalid frequency data",
                    }
                )
                continue

            try:
                batch_prefix = (
                    f"{file_prefix}_{freq_name}"
                    if file_prefix
                    else f"batch_{freq_name}"
                )
                capture_file = self.capture_frequency(
                    freq_hz, duration_s, gain, output_dir, batch_prefix
                )

                results.append(
                    {
                        "name": freq_name,
                        "frequency": freq_hz,
                        "file_path": capture_file,
                        "success": capture_file is not None,
                        "error": None if capture_file else "Capture failed",
                    }
                )

            except Exception as e:
                results.append(
                    {
                        "name": freq_name,
                        "frequency": freq_hz,
                        "file_path": None,
                        "success": False,
                        "error": str(e),
                    }
                )

        return results


class MaritimeAviationScanner:
    """Scanner for maritime and aviation frequencies with voice isolation"""

    def __init__(self):
        self.sdr = SDRPlayCapture()
        self.processor = None  # Will initialize if API key available

        # Initialize audio processing with fallback hierarchy
        self.processor = None
        self.preprocessor = None

        # Try ElevenLabs processor first (if available and API key provided)
        if ElevenLabsRFProcessor:
            try:
                self.processor = ElevenLabsRFProcessor()
                print("✅ ElevenLabs processor initialized")
            except ValueError:
                print("⚠️  No ElevenLabs API key - trying local preprocessing")
            except Exception as e:
                print(f"⚠️  ElevenLabs processor failed: {e}")

        # Fallback to AudioPreprocessor if ElevenLabs not available
        if not self.processor and AudioPreprocessor:
            try:
                self.preprocessor = AudioPreprocessor()
                print("✅ Local audio preprocessor initialized")
            except Exception as e:
                print(f"⚠️  Audio preprocessor failed: {e}")

        # Final fallback - no processing
        if not self.processor and not self.preprocessor:
            print("⚠️  No audio processing available - using raw captures")

        # Key frequencies for maritime and aviation
        self.frequencies = {
            "maritime": {
                "Channel 16 (Emergency)": 156.800e6,  # VHF Marine Emergency
                "Channel 09 (Calling)": 156.450e6,  # VHF Marine Calling
                "Channel 13 (Bridge-to-Bridge)": 156.650e6,  # Ship-to-Ship
                "Channel 22A (Coast Guard)": 157.100e6,  # Coast Guard Working
            },
            "aviation": {
                "Emergency (Guard)": 121.500e6,  # Aviation Emergency
                "Air Traffic Control": 118.100e6,  # Local ATC (varies by location)
                "Approach Control": 119.100e6,  # Approach/Departure
                "Ground Control": 121.900e6,  # Ground Operations
                "ATIS": 118.250e6,  # Automated Terminal Info
            },
        }

    def scan_frequency(self, name, frequency, duration=30):
        """Scan a specific frequency and process through voice isolation"""
        print(f"\n🎯 Scanning: {name}")
        print(f"   Frequency: {frequency/1e6:.3f} MHz")
        print("=" * 60)

        # Capture RF
        rf_file = self.sdr.capture_frequency(frequency, duration)
        if not rf_file:
            return None

        # Process through pipeline
        results = {
            "name": name,
            "frequency": frequency,
            "rf_file": rf_file,
            "processed_file": None,
            "timestamp": datetime.now(),
        }

        try:
            if self.processor:
                # Full pipeline: Preprocess + ElevenLabs
                print("🔧 Processing through ElevenLabs voice isolation...")
                processed_file = self.processor.process_audio(rf_file)
                results["processed_file"] = processed_file

                if processed_file:
                    print(f"✅ Voice isolation complete: {processed_file}")

                    # Play comparison
                    print("\n🎧 Audio Comparison:")
                    print("   Playing ORIGINAL (with noise)...")
                    subprocess.run(["python3", "play_audio.py", str(rf_file)])

                    time.sleep(2)

                    print("   Playing PROCESSED (voice isolated)...")
                    subprocess.run(["python3", "play_audio.py", str(processed_file)])

            elif self.preprocessor:
                # Local preprocessing only
                print("🔧 Processing through local audio preprocessor...")
                processed_file = self.preprocessor.process_file(Path(rf_file))
                results["processed_file"] = str(processed_file)
                print(f"✅ Local preprocessing complete: {processed_file}")

                # Play processed version
                subprocess.run(["python3", "play_audio.py", str(processed_file)])

            else:
                # No processing available
                print("⚠️  No audio processing available - using raw capture")
                results["processed_file"] = rf_file
                subprocess.run(["python3", "play_audio.py", str(rf_file)])

        except Exception as e:
            print(f"❌ Processing failed: {e}")
        return results

    def maritime_scan(self, duration_per_freq=20):
        """Scan maritime frequencies for voice communications"""
        print("🚢 Maritime Communications Scan")
        print("=" * 60)

        results = []
        for name, freq in self.frequencies["maritime"].items():
            result = self.scan_frequency(f"Maritime {name}", freq, duration_per_freq)
            if result:
                results.append(result)

        return results

    def aviation_scan(self, duration_per_freq=20):
        """Scan aviation frequencies for voice communications"""
        print("✈️  Aviation Communications Scan")
        print("=" * 60)

        results = []
        for name, freq in self.frequencies["aviation"].items():
            result = self.scan_frequency(f"Aviation {name}", freq, duration_per_freq)
            if result:
                results.append(result)

        return results

    def demo_scan(self):
        """Demo scan of key frequencies"""
        print("🎯 Maritime & Aviation RF Communications Demo")
        print("   With ElevenLabs Voice Isolation Pipeline")
        print("=" * 70)

        # Focus on most active frequencies
        demo_frequencies = [
            (
                "Maritime Channel 16 (Emergency)",
                self.frequencies["maritime"]["Channel 16 (Emergency)"],
            ),
            (
                "Aviation Guard (Emergency)",
                self.frequencies["aviation"]["Emergency (Guard)"],
            ),
            (
                "Maritime Bridge-to-Bridge",
                self.frequencies["maritime"]["Channel 13 (Bridge-to-Bridge)"],
            ),
        ]

        results = []
        for name, freq in demo_frequencies:
            print(f"\n{'='*20} {name} {'='*20}")
            result = self.scan_frequency(name, freq, duration=25)
            if result:
                results.append(result)

            # Brief pause between frequencies
            time.sleep(3)

        # Summary
        print("\n🎉 Demo Complete!")
        print(f"📁 Captured {len(results)} frequencies")
        for result in results:
            if result["processed_file"]:
                print(
                    f"   ✅ {result['name']}: {result['rf_file']} → {result['processed_file']}"
                )
            else:
                print(
                    f"   ⚠️  {result['name']}: {result['rf_file']} (processing failed)"
                )

        return results


# Backward compatibility alias for older API modules
class MaritimeAviationCapture(MaritimeAviationScanner):
    """Alias to maintain compatibility with legacy imports.

    Older code references `MaritimeAviationCapture`; the implementation is now
    provided by `MaritimeAviationScanner`. This subclass preserves the expected
    name without changing behavior.
    """

    pass


def main():
    """Main demo interface"""
    scanner = MaritimeAviationScanner()

    print("🎙️  Live RF Communications Scanner")
    print("   Maritime & Aviation Voice Isolation Demo")
    print("=" * 60)

    # Check SDRplay connection
    if not scanner.sdr.test_soapy_sdrplay():
        print("\n❌ SDRplay not detected. Please:")
        print("   1. Connect SDRplay RSPdx/RSPduo via USB")
        print("   2. Verify SoapySDR installation: brew install soapysdr")
        print("   3. Install SDRplay module: brew install soapysdrplay3")
        return False

    print("\n🎯 Select scan type:")
    print("   1. Quick demo (3 key frequencies)")
    print("   2. Full maritime scan")
    print("   3. Full aviation scan")
    print("   4. Single frequency")

    try:
        choice = input("\nChoice (1-4): ").strip()

        if choice == "1":
            scanner.demo_scan()
        elif choice == "2":
            scanner.maritime_scan()
        elif choice == "3":
            scanner.aviation_scan()
        elif choice == "4":
            freq_mhz = float(input("Frequency (MHz): "))
            duration = int(input("Duration (seconds, default 30): ") or "30")
            scanner.scan_frequency(f"Custom {freq_mhz}MHz", freq_mhz * 1e6, duration)
        else:
            print("Invalid choice")
            return False

        return True

    except KeyboardInterrupt:
        print("\n👋 Scan interrupted")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
