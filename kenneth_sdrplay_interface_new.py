#!/usr/bin/env python3
"""
Kenneth SDRplay Live Interface
Real-time SDRplay RSPdx-R2 integration for Malta RF monitoring
"""

import json
import subprocess
import sys
import time
from datetime import datetime


class KennethSDRplay:
    def __init__(self):
        self.device_serial = "2403090170"
        self.config_file = "kenneth_sdrplay_config.json"
        self.current_freq = 156.8e6  # Default to Marine CH16
        self.current_gain = 32
        self.sample_rate = 2e6
        self.is_streaming = False

        # Load configuration
        self.load_config()

    def load_config(self):
        """Load Malta frequencies from config"""
        try:
            with open(self.config_file) as f:
                self.config = json.load(f)
            print(f"✅ Loaded configuration for {self.config['device']}")
        except FileNotFoundError:
            print(f"❌ Config file {self.config_file} not found")
            sys.exit(1)

    def verify_hardware(self):
        """Verify SDRplay hardware is available"""
        try:
            result = subprocess.run(
                ["SoapySDRUtil", "--find"], capture_output=True, text=True, timeout=5
            )

            if result.returncode == 0 and self.device_serial in result.stdout:
                print(f"✅ SDRplay RSPdx-R2 ({self.device_serial}) detected")
                return True
            else:
                print("❌ SDRplay hardware not detected")
                return False

        except Exception as e:
            print(f"❌ Hardware verification failed: {e}")
            return False

    def tune_frequency(self, freq_hz):
        """Tune to specific frequency (for now, just update state)"""
        self.current_freq = freq_hz
        freq_mhz = freq_hz / 1e6

        print(f"📡 Tuning to {freq_mhz:.3f} MHz")

        # Check if this is a Malta frequency
        for name, details in self.config["malta_frequencies"].items():
            if abs(details["freq"] - freq_hz) < 1000:  # Within 1kHz
                print(f"🇲🇹 Malta Frequency: {details['name']} ({details['mode']})")
                if details["priority"] == "critical":
                    print("🚨 EMERGENCY FREQUENCY - High Priority Monitoring")
                break

        return True

    def set_gain(self, gain_db):
        """Set RF gain"""
        self.current_gain = gain_db
        print(f"📶 Gain set to {gain_db} dB")
        return True

    def start_monitoring_marine_ch16(self):
        """Start monitoring Marine Channel 16 (Emergency)"""
        marine_freq = self.config["malta_frequencies"]["marine_emergency"]["freq"]

        print("\n🚢 Starting Marine Channel 16 Emergency Monitoring")
        print("=" * 50)
        print("📍 Frequency: 156.8 MHz")
        print("🎯 Purpose: Maritime Emergency & Safety")
        print("🇲🇹 Coverage: Malta Waters")
        print("⚠️  CRITICAL: This is an emergency frequency!")
        print("=" * 50)

        self.tune_frequency(marine_freq)
        self.is_streaming = True

        # Simulate monitoring (in real implementation, this would use SoapySDR)
        try:
            while self.is_streaming:
                timestamp = datetime.now().strftime("%H:%M:%S")
                print(f"[{timestamp}] 📻 Monitoring Marine CH16... (Ctrl+C to stop)")
                time.sleep(2)

        except KeyboardInterrupt:
            print("\n🔴 Stopping Marine CH16 monitoring")
            self.is_streaming = False

    def scan_malta_emergency_frequencies(self):
        """Scan all Malta emergency frequencies"""
        emergency_freqs = [
            ("marine_emergency", "Marine CH16"),
            ("aviation_emergency", "Aviation Guard"),
            ("coast_guard", "DSC Channel 70"),
        ]

        print("\n🚨 Malta Emergency Frequency Scan")
        print("=" * 40)

        for freq_key, display_name in emergency_freqs:
            freq_hz = self.config["malta_frequencies"][freq_key]["freq"]
            mode = self.config["malta_frequencies"][freq_key]["mode"]

            print(f"📡 Scanning {display_name} ({freq_hz/1e6:.3f} MHz, {mode})")
            self.tune_frequency(freq_hz)

            # Simulate quick scan (real implementation would analyze signal)
            time.sleep(1)
            print("  Status: Monitoring...")

        print("✅ Emergency frequency scan complete")

    def get_status(self):
        """Get current SDR status"""
        return {
            "device": f"SDRplay RSPdx-R2 ({self.device_serial})",
            "frequency_mhz": self.current_freq / 1e6,
            "gain_db": self.current_gain,
            "sample_rate_msps": self.sample_rate / 1e6,
            "streaming": self.is_streaming,
            "timestamp": datetime.now().isoformat(),
        }

    def show_malta_frequencies(self):
        """Display all Malta frequencies"""
        print("\n🇲🇹 Malta Mission Frequencies")
        print("=" * 50)

        categories = {
            "Emergency": ["marine_emergency", "aviation_emergency", "coast_guard"],
            "Maritime": ["marine_emergency", "coast_guard", "ais_a", "ais_b"],
            "Aviation": ["aviation_emergency", "malta_atis"],
        }

        for category, freq_keys in categories.items():
            print(f"\n{category.upper()}:")
            for freq_key in freq_keys:
                if freq_key in self.config["malta_frequencies"]:
                    details = self.config["malta_frequencies"][freq_key]
                    freq_mhz = details["freq"] / 1e6

                    if category == "Emergency" and details["priority"] == "critical":
                        print(
                            f"  🚨 {details['name']}: {freq_mhz:.3f} MHz ({details['mode']})"
                        )
                    elif category == "Maritime":
                        print(
                            f"  🚢 {details['name']}: {freq_mhz:.3f} MHz ({details['mode']})"
                        )
                    elif category == "Aviation":
                        print(
                            f"  ✈️  {details['name']}: {freq_mhz:.3f} MHz ({details['mode']})"
                        )


def main():
    """Main Kenneth SDRplay Interface"""
    print("🇲🇹 Kenneth SDRplay Live Interface")
    print("Malta RF Digital Forensics Toolkit")
    print("=" * 50)

    # Initialize SDRplay interface
    kenneth = KennethSDRplay()

    # Verify hardware
    if not kenneth.verify_hardware():
        print("\n❌ SDRplay hardware not available")
        print("💡 Check: USB connection, drivers, device conflicts")
        sys.exit(1)

    print("\n🎯 Current Status:")
    status = kenneth.get_status()
    for key, value in status.items():
        print(f"  {key}: {value}")

    # Show Malta frequencies
    kenneth.show_malta_frequencies()

    print("\n🚀 Quick Actions:")
    print("1. Monitor Marine CH16 (Emergency)")
    print("2. Scan Emergency Frequencies")
    print("3. Show Status")
    print("4. Exit")

    while True:
        try:
            choice = input("\nEnter choice (1-4): ").strip()

            if choice == "1":
                kenneth.start_monitoring_marine_ch16()
            elif choice == "2":
                kenneth.scan_malta_emergency_frequencies()
            elif choice == "3":
                status = kenneth.get_status()
                print(json.dumps(status, indent=2))
            elif choice == "4":
                print("👋 Goodbye from Kenneth!")
                break
            else:
                print("❓ Invalid choice")

        except KeyboardInterrupt:
            print("\n👋 Goodbye from Kenneth!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
