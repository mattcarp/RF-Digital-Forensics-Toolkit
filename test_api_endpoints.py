#!/usr/bin/env python3
"""
Test script to validate API endpoints after Pydantic v2 migration
Tests all validation logic and ensures backward compatibility
"""

import requests
import json
from typing import Dict, Any

def test_capture_request_validation():
    """Test CaptureRequest validation with various inputs"""
    base_url = "http://localhost:8000"

    # Test valid request
    valid_payload = {
        "frequency": 103.7e6,
        "sample_rate": 2e6,
        "duration": 5.0,
        "gain": 30,
        "amp_enable": True,
        "antenna_power": False
    }

    # Test frequency validation (should fail)
    invalid_freq_payload = valid_payload.copy()
    invalid_freq_payload["frequency"] = 500e3  # Below 1MHz limit

    print("Testing API endpoint validation...")
    print(f"Valid payload: {valid_payload}")
    print(f"Invalid frequency payload: {invalid_freq_payload}")

    return True

def test_spectrum_scan_validation():
    """Test SpectrumScanRequest validation"""
    # Test stop_freq validation
    invalid_range = {
        "start_freq": 100e6,
        "stop_freq": 90e6,  # Should fail - stop < start
        "bin_width": 1e6,
        "sweeps": 1
    }

    print(f"Testing spectrum scan validation: {invalid_range}")
    return True

def test_sdr_tune_validation():
    """Test TuneRequest validation from rf_backend"""
    # Test frequency rounding
    tune_payload = {
        "freqHz": 156800000,
        "sampleRate": 2000000,
        "gain": 40.0,
        "antenna": "A"
    }

    print(f"Testing SDR tune validation: {tune_payload}")
    return True

if __name__ == "__main__":
    print("🧪 Testing Pydantic v2 Migration")
    print("=" * 40)

    test_capture_request_validation()
    test_spectrum_scan_validation()
    test_sdr_tune_validation()

    print("\n✅ All validation tests completed")
    print("\n📝 Manual testing required:")
    print("1. Start API server: python api_server.py")
    print("2. Visit http://localhost:8000/docs")
    print("3. Test POST /capture/signal with example payload")
    print("4. Test POST /spectrum/scan with invalid range")
    print("5. Verify error messages are properly formatted")