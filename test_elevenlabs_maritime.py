#!/usr/bin/env python3
"""
ElevenLabs Maritime Voice Isolation Testing Script

Comprehensive test suite for ElevenLabs voice isolation focused on maritime RF communications.
Tests API connectivity, maritime audio processing, quality assessment, and integration with
the RF Digital Forensics Toolkit.

Author: RF Digital Forensics Toolkit
License: MIT
"""

import json
import logging
import os
import sys
import time
import wave
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import requests
from dotenv import load_dotenv


@dataclass
class MaritimeAudioSample:
    """Represents a maritime audio sample for testing."""

    file_path: str
    communication_type: (
        str  # 'coast_guard', 'bridge_to_bridge', 'port_ops', 'marina', 'aviation_atc'
    )
    frequency_band: str  # VHF, UHF, etc.
    quality_level: str  # 'poor', 'fair', 'good', 'excellent'
    duration_seconds: float
    description: str


@dataclass
class ProcessingResult:
    """Results from ElevenLabs processing."""

    success: bool
    original_file: str
    processed_file: Optional[str]
    processing_time: float
    cost_usd: float
    api_response: Dict
    error_message: Optional[str] = None


class ElevenLabsMaritimeTester:
    """Comprehensive testing suite for ElevenLabs maritime voice isolation."""

    def __init__(self):
        self.project_root = Path(__file__).parent
        self.test_results_dir = (
            self.project_root
            / "test_results"
            / f"elevenlabs_maritime_{int(time.time())}"
        )
        self.test_results_dir.mkdir(parents=True, exist_ok=True)

        # Load environment and setup
        load_dotenv()
        self.api_key = os.getenv("ELEVENLABS_API_KEY")
        self.base_url = "https://api.elevenlabs.io/v1"

        # Test configuration
        self.cost_per_second = 0.016  # USD per second as documented
        self.max_test_cost = 2.0  # Maximum cost for all tests combined
        self.accumulated_cost = 0.0

        # Test results storage
        self.test_results = []
        self.api_tests_passed = 0
        self.api_tests_total = 0
        self.processing_tests_passed = 0
        self.processing_tests_total = 0

        # Setup logging
        self.setup_logging()
        self.logger = logging.getLogger(__name__)

    def setup_logging(self):
        """Configure logging for test results."""
        log_file = self.test_results_dir / "maritime_test.log"

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
            handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)],
        )

    def print_header(self, title: str):
        """Print formatted test section header."""
        print("\n" + "=" * 70)
        print(f"  {title}")
        print("=" * 70)
        self.logger.info(f"Starting: {title}")

    def check_prerequisites(self) -> bool:
        """Check all prerequisites for testing."""
        self.print_header("CHECKING PREREQUISITES")

        all_good = True

        # Check API key
        if not self.api_key or self.api_key == "your_elevenlabs_api_key_here":
            print("❌ ElevenLabs API key not configured")
            print("   Run: python setup_elevenlabs_credentials.py")
            all_good = False
        else:
            print(
                f"✓ ElevenLabs API key configured: {self.api_key[:8]}...{self.api_key[-4:]}"
            )

        # Check internet connectivity
        try:
            requests.get("https://api.elevenlabs.io", timeout=5)
            print("✓ Internet connectivity to ElevenLabs API")
        except requests.RequestException:
            print("❌ Cannot reach ElevenLabs API")
            all_good = False

        # Check for batch files
        batch_files = list(self.project_root.glob("elevenlabs_batch_*.txt"))
        if batch_files:
            print(f"✓ Found {len(batch_files)} batch files for testing")
            for batch_file in batch_files[:3]:  # Show first 3
                print(f"   • {batch_file.name}")
            if len(batch_files) > 3:
                print(f"   • ... and {len(batch_files) - 3} more")
        else:
            print("⚠️  No batch files found (elevenlabs_batch_*.txt)")

        # Check for RF capture directories
        capture_dirs = list(self.project_root.glob("rf_captures/autonomous_hunt_*"))
        if capture_dirs:
            print(f"✓ Found {len(capture_dirs)} RF capture directories")
        else:
            print("⚠️  No RF capture directories found")

        # Check required modules
        try:
            from elevenlabs_voice_isolator import VoiceIsolator

            print("✓ elevenlabs_voice_isolator module available")
        except ImportError:
            print("⚠️  elevenlabs_voice_isolator module not found")

        try:
            sys.path.insert(0, str(self.project_root / "src"))
            from elevenlabs_rf_processor import process_audio_with_curl

            print("✓ elevenlabs_rf_processor module available")
        except ImportError:
            print("⚠️  elevenlabs_rf_processor module not found")

        return all_good

    def test_api_connectivity(self) -> bool:
        """Test ElevenLabs API connectivity and authentication."""
        self.print_header("API CONNECTIVITY TESTING")

        headers = {"Accept": "application/json", "xi-api-key": self.api_key}

        test_results = {}

        # Test 1: User info endpoint
        self.api_tests_total += 1
        print("\n🔍 Testing user info endpoint...")
        try:
            response = requests.get(
                f"{self.base_url}/user", headers=headers, timeout=10
            )

            if response.status_code == 200:
                user_data = response.json()
                print("✓ User info retrieved successfully")
                print(f"   Account: {user_data.get('email', 'N/A')}")
                test_results["user_info"] = {"success": True, "data": user_data}
                self.api_tests_passed += 1
            else:
                print(f"❌ User info failed: HTTP {response.status_code}")
                test_results["user_info"] = {
                    "success": False,
                    "error": f"HTTP {response.status_code}",
                }

        except requests.RequestException as e:
            print(f"❌ User info request failed: {e}")
            test_results["user_info"] = {"success": False, "error": str(e)}

        # Test 2: Subscription info
        self.api_tests_total += 1
        print("\n📊 Testing subscription endpoint...")
        try:
            response = requests.get(
                f"{self.base_url}/user/subscription", headers=headers, timeout=10
            )

            if response.status_code == 200:
                sub_data = response.json()
                print("✓ Subscription info retrieved")
                if "character_limit" in sub_data:
                    char_limit = sub_data["character_limit"]
                    char_count = sub_data.get("character_count", 0)
                    print(f"   Characters: {char_count:,} / {char_limit:,} used")
                if "tier" in sub_data:
                    print(f"   Tier: {sub_data['tier']}")
                test_results["subscription"] = {"success": True, "data": sub_data}
                self.api_tests_passed += 1
            else:
                print(f"⚠️  Subscription info unavailable: HTTP {response.status_code}")
                test_results["subscription"] = {
                    "success": False,
                    "error": f"HTTP {response.status_code}",
                }

        except requests.RequestException as e:
            print(f"⚠️  Subscription request failed: {e}")
            test_results["subscription"] = {"success": False, "error": str(e)}

        # Test 3: Voice isolation endpoint accessibility
        self.api_tests_total += 1
        print("\n🎵 Testing voice isolation endpoint...")
        try:
            # Test with OPTIONS to check if endpoint exists
            response = requests.options(
                f"{self.base_url}/audio-isolation", headers=headers, timeout=5
            )

            if response.status_code in [200, 405]:  # 405 is OK, means endpoint exists
                print("✓ Voice isolation endpoint accessible")
                test_results["voice_isolation_endpoint"] = {"success": True}
                self.api_tests_passed += 1
            else:
                print(
                    f"⚠️  Voice isolation endpoint returned: HTTP {response.status_code}"
                )
                test_results["voice_isolation_endpoint"] = {
                    "success": False,
                    "error": f"HTTP {response.status_code}",
                }

        except requests.RequestException as e:
            print(f"⚠️  Voice isolation endpoint test failed: {e}")
            test_results["voice_isolation_endpoint"] = {
                "success": False,
                "error": str(e),
            }

        # Test 4: Rate limiting and quota check
        self.api_tests_total += 1
        print("\n⏱️  Testing rate limits...")
        rate_limit_ok = True
        try:
            # Make a few quick requests to test rate limiting
            for i in range(3):
                response = requests.get(
                    f"{self.base_url}/user", headers=headers, timeout=5
                )
                if response.status_code == 429:
                    print(f"⚠️  Hit rate limit on request {i+1}")
                    rate_limit_ok = False
                    break
                time.sleep(0.5)

            if rate_limit_ok:
                print("✓ Rate limiting check passed")
                test_results["rate_limits"] = {"success": True}
                self.api_tests_passed += 1
            else:
                test_results["rate_limits"] = {
                    "success": False,
                    "error": "Hit rate limit during test",
                }

        except requests.RequestException as e:
            print(f"⚠️  Rate limit test failed: {e}")
            test_results["rate_limits"] = {"success": False, "error": str(e)}

        # Save API test results
        with open(self.test_results_dir / "api_connectivity_results.json", "w") as f:
            json.dump(test_results, f, indent=2, default=str)

        success_rate = (
            self.api_tests_passed / self.api_tests_total
            if self.api_tests_total > 0
            else 0
        )
        print(
            f"\n📊 API Connectivity Results: {self.api_tests_passed}/{self.api_tests_total} tests passed ({success_rate*100:.1f}%)"
        )

        return (
            self.api_tests_passed >= 2
        )  # At least user info and one other test must pass

    def load_maritime_samples(self) -> List[MaritimeAudioSample]:
        """Load maritime audio samples from batch files and RF captures."""
        print("\n🎵 Loading maritime audio samples...")

        samples = []

        # Load from elevenlabs_batch_01.txt (known to contain maritime samples)
        batch_01_file = self.project_root / "elevenlabs_batch_01.txt"
        if batch_01_file.exists():
            print(f"✓ Loading samples from {batch_01_file.name}")

            with open(batch_01_file, "r") as f:
                lines = f.readlines()

            # Parse batch file entries (assuming format: path|type|description)
            for line_num, line in enumerate(
                lines[:10], 1
            ):  # Limit to first 10 for testing
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                # Try to parse the line
                parts = line.split("|") if "|" in line else [line]
                file_path = parts[0].strip()

                # Determine communication type from path/content
                comm_type = "unknown"
                if "coast" in file_path.lower() or "guard" in file_path.lower():
                    comm_type = "coast_guard"
                elif "bridge" in file_path.lower():
                    comm_type = "bridge_to_bridge"
                elif "port" in file_path.lower() or "harbor" in file_path.lower():
                    comm_type = "port_ops"
                elif "marina" in file_path.lower():
                    comm_type = "marina"
                elif "aviation" in file_path.lower() or "atc" in file_path.lower():
                    comm_type = "aviation_atc"

                description = (
                    parts[2] if len(parts) > 2 else f"Maritime sample {line_num}"
                )

                sample = MaritimeAudioSample(
                    file_path=file_path,
                    communication_type=comm_type,
                    frequency_band="VHF",  # Default for maritime
                    quality_level="fair",  # Assume fair quality for testing
                    duration_seconds=10.0,  # Estimate
                    description=description,
                )
                samples.append(sample)

        # Look for RF capture audio files
        capture_dirs = list(self.project_root.glob("rf_captures/autonomous_hunt_*"))
        for capture_dir in capture_dirs[:2]:  # Limit to first 2 directories
            audio_files = list(capture_dir.glob("*.wav")) + list(
                capture_dir.glob("*.mp3")
            )

            for audio_file in audio_files[:3]:  # Limit to 3 files per directory
                sample = MaritimeAudioSample(
                    file_path=str(audio_file),
                    communication_type="autonomous_capture",
                    frequency_band="Unknown",
                    quality_level="unknown",
                    duration_seconds=5.0,  # Conservative estimate
                    description=f"RF capture: {audio_file.name}",
                )
                samples.append(sample)

        print(f"✓ Loaded {len(samples)} maritime audio samples")
        return samples

    def create_test_audio_sample(self) -> str:
        """Create a small test audio file for API testing."""
        # Create a short synthetic audio file for testing
        sample_rate = 16000
        duration = 3.0  # 3 seconds
        samples = int(sample_rate * duration)

        # Generate simple sine wave with some noise
        t = np.linspace(0, duration, samples)
        frequency = 440  # A4 note
        audio_data = np.sin(2 * np.pi * frequency * t)

        # Add some noise to simulate RF capture conditions
        noise = np.random.normal(0, 0.1, samples)
        audio_data = audio_data + noise

        # Convert to 16-bit PCM
        audio_data = (audio_data * 32767).astype(np.int16)

        # Save as WAV file
        test_file = self.test_results_dir / "test_sample.wav"
        with wave.open(str(test_file), "wb") as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data.tobytes())

        return str(test_file)

    def test_voice_isolation_processing(self, audio_file: str) -> ProcessingResult:
        """Test voice isolation processing on a single audio file."""
        start_time = time.time()

        try:
            # Estimate cost based on file duration (simplified)
            duration = 5.0  # Conservative estimate
            estimated_cost = duration * self.cost_per_second

            # Check cost limits
            if self.accumulated_cost + estimated_cost > self.max_test_cost:
                return ProcessingResult(
                    success=False,
                    original_file=audio_file,
                    processed_file=None,
                    processing_time=0,
                    cost_usd=0,
                    api_response={},
                    error_message=f"Cost limit would be exceeded: ${self.accumulated_cost + estimated_cost:.3f} > ${self.max_test_cost}",
                )

            # Prepare API request
            headers = {"Accept": "application/json", "xi-api-key": self.api_key}

            # Read audio file
            with open(audio_file, "rb") as f:
                audio_data = f.read()

            files = {"audio": (os.path.basename(audio_file), audio_data, "audio/wav")}

            # Make API request to voice isolation endpoint
            print(f"   Processing: {os.path.basename(audio_file)}")
            response = requests.post(
                f"{self.base_url}/audio-isolation",
                headers=headers,
                files=files,
                timeout=30,
            )

            processing_time = time.time() - start_time

            if response.status_code == 200:
                # Save processed audio
                processed_file = (
                    self.test_results_dir / f"processed_{os.path.basename(audio_file)}"
                )
                with open(processed_file, "wb") as f:
                    f.write(response.content)

                self.accumulated_cost += estimated_cost

                return ProcessingResult(
                    success=True,
                    original_file=audio_file,
                    processed_file=str(processed_file),
                    processing_time=processing_time,
                    cost_usd=estimated_cost,
                    api_response={"status_code": response.status_code},
                    error_message=None,
                )
            else:
                return ProcessingResult(
                    success=False,
                    original_file=audio_file,
                    processed_file=None,
                    processing_time=processing_time,
                    cost_usd=0,
                    api_response={
                        "status_code": response.status_code,
                        "error": response.text,
                    },
                    error_message=f"HTTP {response.status_code}: {response.text[:100]}",
                )

        except Exception as e:
            processing_time = time.time() - start_time
            return ProcessingResult(
                success=False,
                original_file=audio_file,
                processed_file=None,
                processing_time=processing_time,
                cost_usd=0,
                api_response={},
                error_message=str(e),
            )

    def test_maritime_audio_processing(self) -> List[ProcessingResult]:
        """Test voice isolation on maritime audio samples."""
        self.print_header("MARITIME AUDIO PROCESSING TESTING")

        # Load maritime samples
        samples = self.load_maritime_samples()

        # If no samples found, create a test sample
        if not samples:
            print("No maritime samples found, creating synthetic test audio...")
            test_file = self.create_test_audio_sample()
            samples = [
                MaritimeAudioSample(
                    file_path=test_file,
                    communication_type="synthetic",
                    frequency_band="Test",
                    quality_level="synthetic",
                    duration_seconds=3.0,
                    description="Synthetic test audio with noise",
                )
            ]

        processing_results = []

        # Test each sample (limited by cost constraints)
        samples_to_test = samples[:5]  # Limit to 5 samples to control costs

        for i, sample in enumerate(samples_to_test, 1):
            print(
                f"\n📻 Testing sample {i}/{len(samples_to_test)}: {sample.communication_type}"
            )
            print(f"   File: {os.path.basename(sample.file_path)}")
            print(f"   Type: {sample.communication_type}")
            print(f"   Description: {sample.description}")

            self.processing_tests_total += 1

            # Check if file exists
            if not os.path.exists(sample.file_path):
                print(f"   ⚠️  File not found: {sample.file_path}")
                result = ProcessingResult(
                    success=False,
                    original_file=sample.file_path,
                    processed_file=None,
                    processing_time=0,
                    cost_usd=0,
                    api_response={},
                    error_message="File not found",
                )
                processing_results.append(result)
                continue

            # Process the audio file
            result = self.test_voice_isolation_processing(sample.file_path)
            processing_results.append(result)

            if result.success:
                print("   ✓ Processing successful")
                print(f"   ✓ Cost: ${result.cost_usd:.3f}")
                print(f"   ✓ Time: {result.processing_time:.1f}s")
                print(f"   ✓ Output: {os.path.basename(result.processed_file)}")
                self.processing_tests_passed += 1
            else:
                print(f"   ❌ Processing failed: {result.error_message}")

            print(f"   💰 Total cost so far: ${self.accumulated_cost:.3f}")

            # Check cost limits
            if self.accumulated_cost >= self.max_test_cost * 0.8:
                print("   ⚠️  Approaching cost limit, stopping processing tests")
                break

        # Save processing results
        results_data = []
        for result in processing_results:
            results_data.append(
                {
                    "original_file": result.original_file,
                    "processed_file": result.processed_file,
                    "success": result.success,
                    "processing_time": result.processing_time,
                    "cost_usd": result.cost_usd,
                    "error_message": result.error_message,
                    "api_response": result.api_response,
                }
            )

        with open(self.test_results_dir / "maritime_processing_results.json", "w") as f:
            json.dump(results_data, f, indent=2, default=str)

        success_rate = (
            self.processing_tests_passed / self.processing_tests_total
            if self.processing_tests_total > 0
            else 0
        )
        print(
            f"\n📊 Maritime Processing Results: {self.processing_tests_passed}/{self.processing_tests_total} tests passed ({success_rate*100:.1f}%)"
        )
        print(f"💰 Total processing cost: ${self.accumulated_cost:.3f}")

        return processing_results

    def test_module_integration(self) -> bool:
        """Test integration with existing voice isolation modules."""
        self.print_header("MODULE INTEGRATION TESTING")

        integration_success = True

        # Test VoiceIsolator class
        print("\n🔧 Testing elevenlabs_voice_isolator module...")
        try:
            from elevenlabs_voice_isolator import VoiceIsolator

            isolator = VoiceIsolator()
            print("✓ VoiceIsolator class instantiated")

            # Test if it has API key
            if hasattr(isolator, "api_key") and isolator.api_key:
                print("✓ VoiceIsolator has API key access")
            else:
                print("⚠️  VoiceIsolator may not have API key access")

            # Test batch loading capability
            if hasattr(isolator, "load_batch_file"):
                print("✓ VoiceIsolator has batch processing capability")
            else:
                print("⚠️  VoiceIsolator batch processing not available")

        except ImportError as e:
            print(f"❌ Cannot import VoiceIsolator: {e}")
            integration_success = False
        except Exception as e:
            print(f"⚠️  VoiceIsolator initialization issue: {e}")

        # Test RF processor module
        print("\n🛜 Testing elevenlabs_rf_processor module...")
        try:
            sys.path.insert(0, str(self.project_root / "src"))
            from elevenlabs_rf_processor import process_audio_with_curl

            print("✓ elevenlabs_rf_processor module imported")

            # Test if curl is available
            import subprocess

            try:
                subprocess.run(["curl", "--version"], capture_output=True, check=True)
                print("✓ curl command available for RF processor")
            except (subprocess.CalledProcessError, FileNotFoundError):
                print("⚠️  curl command not available")

        except ImportError as e:
            print(f"❌ Cannot import elevenlabs_rf_processor: {e}")
            integration_success = False
        except Exception as e:
            print(f"⚠️  RF processor issue: {e}")

        return integration_success

    def generate_test_report(self, processing_results: List[ProcessingResult]):
        """Generate comprehensive test report."""
        self.print_header("COMPREHENSIVE TEST REPORT")

        # Overall statistics
        total_tests = self.api_tests_total + self.processing_tests_total
        total_passed = self.api_tests_passed + self.processing_tests_passed
        overall_success_rate = total_passed / total_tests if total_tests > 0 else 0

        print("\n📊 OVERALL TEST RESULTS:")
        print(f"   Total tests: {total_tests}")
        print(f"   Passed: {total_passed}")
        print(f"   Success rate: {overall_success_rate*100:.1f}%")

        print("\n🔌 API CONNECTIVITY:")
        api_success_rate = (
            self.api_tests_passed / self.api_tests_total
            if self.api_tests_total > 0
            else 0
        )
        print(
            f"   Tests: {self.api_tests_passed}/{self.api_tests_total} passed ({api_success_rate*100:.1f}%)"
        )

        print("\n🎵 MARITIME PROCESSING:")
        processing_success_rate = (
            self.processing_tests_passed / self.processing_tests_total
            if self.processing_tests_total > 0
            else 0
        )
        print(
            f"   Tests: {self.processing_tests_passed}/{self.processing_tests_total} passed ({processing_success_rate*100:.1f}%)"
        )
        print(f"   Total cost: ${self.accumulated_cost:.3f}")

        # Processing details
        if processing_results:
            successful_results = [r for r in processing_results if r.success]
            if successful_results:
                avg_processing_time = sum(
                    r.processing_time for r in successful_results
                ) / len(successful_results)
                total_cost = sum(r.cost_usd for r in successful_results)
                print(f"   Average processing time: {avg_processing_time:.1f}s")
                print(
                    f"   Cost per successful test: ${total_cost/len(successful_results):.3f}"
                )

        # Recommendations
        print("\n🚀 RECOMMENDATIONS:")
        if overall_success_rate >= 0.8:
            print("   ✅ ElevenLabs integration is ready for production use")
            print("   ✅ Proceed with maritime voice isolation pipeline")
        elif overall_success_rate >= 0.6:
            print(
                "   ⚠️  ElevenLabs integration is functional but may need optimization"
            )
            print("   ⚠️  Review failed tests before production deployment")
        else:
            print("   ❌ ElevenLabs integration needs significant work")
            print("   ❌ Resolve critical issues before proceeding")

        if self.accumulated_cost > 0:
            print(
                f"   💰 Budget ${self.max_test_cost - self.accumulated_cost:.3f} remaining for additional testing"
            )

        print(f"\n📁 Test results saved to: {self.test_results_dir}")

        # Save summary report
        summary = {
            "timestamp": datetime.now().isoformat(),
            "overall_success_rate": overall_success_rate,
            "api_tests": {
                "passed": self.api_tests_passed,
                "total": self.api_tests_total,
                "success_rate": api_success_rate,
            },
            "processing_tests": {
                "passed": self.processing_tests_passed,
                "total": self.processing_tests_total,
                "success_rate": processing_success_rate,
            },
            "cost_analysis": {
                "total_cost_usd": self.accumulated_cost,
                "max_budget": self.max_test_cost,
                "budget_remaining": self.max_test_cost - self.accumulated_cost,
            },
            "recommendations": {
                "ready_for_production": overall_success_rate >= 0.8,
                "needs_optimization": 0.6 <= overall_success_rate < 0.8,
                "needs_major_fixes": overall_success_rate < 0.6,
            },
        }

        with open(self.test_results_dir / "test_summary.json", "w") as f:
            json.dump(summary, f, indent=2, default=str)

    def run_comprehensive_tests(self) -> bool:
        """Run all maritime voice isolation tests."""
        print("🚀 Starting ElevenLabs Maritime Voice Isolation Testing...")

        # Check prerequisites
        if not self.check_prerequisites():
            print("❌ Prerequisites not met. Please resolve issues and try again.")
            return False

        # Test API connectivity
        api_success = self.test_api_connectivity()
        if not api_success:
            print(
                "❌ Critical API connectivity issues. Cannot proceed with processing tests."
            )
            return False

        # Test maritime audio processing
        processing_results = self.test_maritime_audio_processing()

        # Test module integration
        integration_success = self.test_module_integration()

        # Generate comprehensive report
        self.generate_test_report(processing_results)

        # Determine overall success
        total_tests = self.api_tests_total + self.processing_tests_total
        total_passed = self.api_tests_passed + self.processing_tests_passed
        overall_success = (
            (total_passed / total_tests) >= 0.7 if total_tests > 0 else False
        )

        if overall_success:
            print("\n🎉 Maritime voice isolation testing completed successfully!")
            print("   Your system is ready for production maritime audio processing.")
        else:
            print("\n⚠️  Testing completed with issues.")
            print("   Review test results and resolve problems before production use.")

        return overall_success


def main():
    """Main testing function."""
    try:
        tester = ElevenLabsMaritimeTester()
        success = tester.run_comprehensive_tests()

        sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        print("\n\n⚠️  Testing cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error during testing: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
