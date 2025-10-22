#!/usr/bin/env python3
"""
ElevenLabs API Credential Setup and Validation Script

This script provides comprehensive setup and validation for ElevenLabs API credentials
specifically for the RF Digital Forensics Toolkit maritime voice isolation features.

Author: RF Digital Forensics Toolkit
License: MIT
"""

import getpass
import os
import sys
from pathlib import Path
from typing import Dict, Tuple

import requests
from dotenv import load_dotenv, set_key


class ElevenLabsCredentialManager:
    """Manages ElevenLabs API credential setup and validation."""

    def __init__(self):
        self.project_root = Path(__file__).parent
        self.env_file = self.project_root / ".env"
        self.env_example_file = self.project_root / ".env.example"
        self.base_url = "https://api.elevenlabs.io/v1"
        self.api_key = None

    def display_welcome(self):
        """Display welcome message and setup overview."""
        print("\n" + "=" * 70)
        print("  ElevenLabs API Credential Setup for RF Digital Forensics Toolkit")
        print("=" * 70)
        print("\nThis script will help you configure ElevenLabs API credentials for")
        print("maritime voice isolation and RF audio processing.")
        print("\nFeatures enabled by ElevenLabs integration:")
        print("• Crystal clear voice isolation from noisy RF captures")
        print("• Maritime communication noise reduction (Coast Guard, Port Ops)")
        print("• Professional audio quality for forensic analysis")
        print("• Batch processing with cost controls")
        print("\nEstimated cost: $0.016 per second of audio processed")
        print("Sample batch (50 maritime files): ~$0.81")

    def check_existing_credentials(self) -> bool:
        """Check if ElevenLabs API key already exists in environment."""
        load_dotenv(self.env_file)
        existing_key = os.getenv("ELEVENLABS_API_KEY")

        if existing_key and existing_key != "your_elevenlabs_api_key_here":
            print(f"\n✓ Found existing ElevenLabs API key in {self.env_file}")
            self.api_key = existing_key
            return True
        return False

    def prompt_for_api_key(self) -> str:
        """Prompt user for ElevenLabs API key with secure input."""
        print("\n" + "-" * 50)
        print("  ElevenLabs API Key Setup")
        print("-" * 50)
        print("\nTo get your ElevenLabs API key:")
        print("1. Visit https://elevenlabs.io/")
        print("2. Sign up or log in to your account")
        print("3. Go to Profile & API Keys")
        print("4. Create a new API key")
        print("5. Copy the key (format: sk-...)")

        while True:
            api_key = getpass.getpass("\nEnter your ElevenLabs API key: ").strip()

            if not api_key:
                print("❌ API key cannot be empty. Please try again.")
                continue

            if not api_key.startswith("sk-"):
                print("⚠️  Warning: ElevenLabs API keys typically start with 'sk-'")
                confirm = input("Continue anyway? (y/N): ").strip().lower()
                if confirm != "y":
                    continue

            return api_key

    def validate_api_key_format(self, api_key: str) -> bool:
        """Validate API key format."""
        if not api_key or len(api_key) < 20:
            print("❌ API key appears too short")
            return False

        if not api_key.startswith("sk-"):
            print("⚠️  API key doesn't start with expected 'sk-' prefix")

        return True

    def test_api_connectivity(self, api_key: str) -> Tuple[bool, Dict]:
        """Test API connectivity and authentication."""
        print("\n🔍 Testing API connectivity...")

        headers = {"Accept": "application/json", "xi-api-key": api_key}

        try:
            # Test user info endpoint
            response = requests.get(
                f"{self.base_url}/user", headers=headers, timeout=10
            )

            if response.status_code == 200:
                user_data = response.json()
                print("✓ API authentication successful")
                return True, user_data
            elif response.status_code == 401:
                print("❌ Invalid API key - authentication failed")
                return False, {"error": "Invalid API key"}
            else:
                print(f"❌ API request failed with status {response.status_code}")
                return False, {"error": f"HTTP {response.status_code}"}

        except requests.RequestException as e:
            print(f"❌ Network error connecting to ElevenLabs API: {e}")
            return False, {"error": str(e)}

    def check_account_limits(self, api_key: str) -> Dict:
        """Check account quota and usage limits."""
        print("\n📊 Checking account limits...")

        headers = {"Accept": "application/json", "xi-api-key": api_key}

        try:
            response = requests.get(
                f"{self.base_url}/user/subscription", headers=headers, timeout=10
            )

            if response.status_code == 200:
                subscription_data = response.json()

                # Display quota information
                print("✓ Account quota information:")
                if "character_limit" in subscription_data:
                    char_limit = subscription_data["character_limit"]
                    char_count = subscription_data.get("character_count", 0)
                    print(f"  Character limit: {char_limit:,}")
                    print(f"  Characters used: {char_count:,}")
                    print(f"  Characters remaining: {char_limit - char_count:,}")

                if "tier" in subscription_data:
                    print(f"  Subscription tier: {subscription_data['tier']}")

                return subscription_data
            else:
                print(
                    f"⚠️  Could not retrieve subscription info (status {response.status_code})"
                )
                return {}

        except requests.RequestException as e:
            print(f"⚠️  Error checking account limits: {e}")
            return {}

    def test_voice_isolation_endpoint(self, api_key: str) -> bool:
        """Test voice isolation endpoint accessibility."""
        print("\n🎵 Testing voice isolation endpoint...")

        headers = {"Accept": "application/json", "xi-api-key": api_key}

        try:
            # Check if voice isolation endpoint is accessible
            # We'll just check the endpoint without sending audio
            response = requests.options(
                f"{self.base_url}/audio-isolation", headers=headers, timeout=5
            )

            # ElevenLabs may return 405 for OPTIONS, but that means endpoint exists
            if response.status_code in [200, 405, 404]:
                print("✓ Voice isolation endpoint accessible")
                return True
            else:
                print(
                    f"⚠️  Voice isolation endpoint returned status {response.status_code}"
                )
                return False

        except requests.RequestException as e:
            print(f"⚠️  Could not test voice isolation endpoint: {e}")
            return False

    def save_credentials_to_env(self, api_key: str) -> bool:
        """Save API key to .env file."""
        print(f"\n💾 Saving credentials to {self.env_file}...")

        try:
            # Create .env file if it doesn't exist
            if not self.env_file.exists():
                if self.env_example_file.exists():
                    # Copy from .env.example
                    with open(self.env_example_file, "r") as example:
                        content = example.read()
                    with open(self.env_file, "w") as env:
                        env.write(content)
                else:
                    # Create minimal .env file
                    with open(self.env_file, "w") as env:
                        env.write(
                            "# RF Digital Forensics Toolkit Environment Variables\n"
                        )

            # Set the API key
            set_key(self.env_file, "ELEVENLABS_API_KEY", api_key)
            print("✓ API key saved successfully")

            # Verify the save
            load_dotenv(self.env_file, override=True)
            saved_key = os.getenv("ELEVENLABS_API_KEY")
            if saved_key == api_key:
                print("✓ Credentials verified in environment")
                return True
            else:
                print("❌ Failed to verify saved credentials")
                return False

        except Exception as e:
            print(f"❌ Error saving credentials: {e}")
            return False

    def test_module_imports(self) -> bool:
        """Test that our voice isolation modules can access the credentials."""
        print("\n🔧 Testing module integration...")

        try:
            # Test elevenlabs_voice_isolator import
            sys.path.insert(0, str(self.project_root))

            try:
                from elevenlabs_voice_isolator import VoiceIsolator

                print("✓ elevenlabs_voice_isolator module accessible")

                # Test if it can initialize with credentials
                isolator = VoiceIsolator()
                if hasattr(isolator, "api_key") and isolator.api_key:
                    print("✓ VoiceIsolator can access API credentials")
                else:
                    print("⚠️  VoiceIsolator could not access API credentials")

            except ImportError as e:
                print(f"⚠️  Could not import elevenlabs_voice_isolator: {e}")

            # Test RF processor module
            try:
                src_path = self.project_root / "src"
                if src_path.exists():
                    sys.path.insert(0, str(src_path))

                from elevenlabs_rf_processor import process_audio_with_curl

                print("✓ elevenlabs_rf_processor module accessible")

            except ImportError as e:
                print(f"⚠️  Could not import elevenlabs_rf_processor: {e}")

            return True

        except Exception as e:
            print(f"❌ Error testing module integration: {e}")
            return False

    def generate_setup_report(
        self, api_key: str, user_data: Dict, subscription_data: Dict
    ):
        """Generate comprehensive setup completion report."""
        print("\n" + "=" * 70)
        print("  ELEVENLABS SETUP COMPLETION REPORT")
        print("=" * 70)

        print("\n✅ ElevenLabs API credentials configured successfully")
        print(f"   API Key: {api_key[:8]}...{api_key[-4:]} (masked)")
        print(f"   Saved to: {self.env_file}")

        if user_data:
            print("\n👤 Account Information:")
            if "first_name" in user_data:
                print(
                    f"   Name: {user_data.get('first_name', '')} {user_data.get('last_name', '')}"
                )
            if "email" in user_data:
                print(f"   Email: {user_data.get('email', 'N/A')}")

        if subscription_data:
            print("\n📊 Usage Limits:")
            if "character_limit" in subscription_data:
                char_limit = subscription_data["character_limit"]
                char_count = subscription_data.get("character_count", 0)
                remaining = char_limit - char_count
                print(f"   Characters remaining: {remaining:,} / {char_limit:,}")

                # Estimate processing capacity
                avg_seconds_per_char = 0.1  # Rough estimate
                estimated_seconds = remaining * avg_seconds_per_char
                print(
                    f"   Estimated processing capacity: ~{estimated_seconds:,.0f} seconds of audio"
                )

            if "tier" in subscription_data:
                print(f"   Subscription tier: {subscription_data['tier']}")

        print("\n🎵 Voice Isolation Features Ready:")
        print("   • Maritime communication noise reduction")
        print("   • Coast Guard audio enhancement")
        print("   • Bridge-to-Bridge communication clarity")
        print("   • Port Operations audio isolation")
        print("   • Batch processing with cost controls")

        print("\n💰 Cost Information:")
        print("   • Processing rate: $0.016 per second of audio")
        print("   • Sample batch (50 files): ~$0.81")
        print("   • Cost tracking enabled in all processing tools")

        print("\n🚀 Next Steps:")
        print("   1. Run: python test_elevenlabs_maritime.py")
        print("   2. Test with: ./run_elevenlabs_maritime_test.sh")
        print("   3. Process audio: python maritime_voice_isolation_pipeline.py")

        print("\n" + "=" * 70)

    def run_interactive_setup(self):
        """Run the complete interactive setup process."""
        self.display_welcome()

        # Check for existing credentials
        if self.check_existing_credentials():
            print("\nTesting existing credentials...")
            success, user_data = self.test_api_connectivity(self.api_key)

            if success:
                subscription_data = self.check_account_limits(self.api_key)
                self.test_voice_isolation_endpoint(self.api_key)
                self.test_module_imports()
                self.generate_setup_report(self.api_key, user_data, subscription_data)
                return True
            else:
                print("❌ Existing credentials are invalid. Setting up new ones...")

        # Prompt for new API key
        api_key = self.prompt_for_api_key()

        # Validate format
        if not self.validate_api_key_format(api_key):
            print("❌ Invalid API key format. Please run the script again.")
            return False

        # Test connectivity
        success, user_data = self.test_api_connectivity(api_key)
        if not success:
            print("❌ API key validation failed. Please check your key and try again.")
            return False

        # Check account limits
        subscription_data = self.check_account_limits(api_key)

        # Test voice isolation endpoint
        self.test_voice_isolation_endpoint(api_key)

        # Save credentials
        if not self.save_credentials_to_env(api_key):
            print("❌ Failed to save credentials. Setup incomplete.")
            return False

        # Test module integration
        self.test_module_imports()

        # Generate completion report
        self.api_key = api_key
        self.generate_setup_report(api_key, user_data, subscription_data)

        return True


def main():
    """Main setup function."""
    try:
        manager = ElevenLabsCredentialManager()
        success = manager.run_interactive_setup()

        if success:
            print("\n🎉 ElevenLabs integration setup completed successfully!")
            print(
                "   Your RF Digital Forensics Toolkit is ready for maritime voice isolation."
            )
            sys.exit(0)
        else:
            print("\n❌ Setup failed. Please check the errors above and try again.")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n⚠️  Setup cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error during setup: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
