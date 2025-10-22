#!/usr/bin/env python3
"""
Stage 1: SDRplay Maritime Validation Script
SoapySDR find/probe + quick 5s capture on 156.800 MHz
"""
import logging
import subprocess
import sys

import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Add src to path for imports
sys.path.insert(0, "src")

try:
    from sdrplay_interface import SDRPlayInterface
except ImportError as e:
    logger.error(f"Import error: {e}")
    logger.error("Make sure sdrplay_interface.py is available")
    sys.exit(1)


def run_soapysdr_find():
    """Run SoapySDRUtil --find and return True if SDRplay detected"""
    try:
        logger.info("Running SoapySDRUtil --find...")
        result = subprocess.run(
            ["SoapySDRUtil", "--find"], capture_output=True, text=True, timeout=10
        )

        logger.info(f"SoapySDRUtil --find output:\n{result.stdout}")
        if result.stderr:
            logger.warning(f"SoapySDRUtil --find stderr:\n{result.stderr}")

        # Check if SDRplay is detected
        if "sdrplay" in result.stdout.lower():
            logger.info("✓ SDRplay device detected")
            return True
        else:
            logger.error("✗ No SDRplay device detected")
            return False

    except subprocess.TimeoutExpired:
        logger.error("✗ SoapySDRUtil --find timed out")
        return False
    except FileNotFoundError:
        logger.error("✗ SoapySDRUtil not found - is SoapySDR installed?")
        return False
    except Exception as e:
        logger.error(f"✗ Error running SoapySDRUtil --find: {e}")
        return False


def run_soapysdr_probe():
    """Run SoapySDRUtil --probe on SDRplay device"""
    try:
        logger.info("Running SoapySDRUtil --probe on SDRplay...")
        result = subprocess.run(
            ["SoapySDRUtil", '--probe="driver=sdrplay"'],
            capture_output=True,
            text=True,
            timeout=15,
        )

        logger.info(f"SoapySDRUtil --probe output:\n{result.stdout}")
        if result.stderr:
            logger.warning(f"SoapySDRUtil --probe stderr:\n{result.stderr}")

        # Check for successful probe
        if result.returncode == 0 and "sdrplay" in result.stdout.lower():
            logger.info("✓ SDRplay device probe successful")
            return True
        else:
            logger.error("✗ SDRplay device probe failed")
            return False

    except subprocess.TimeoutExpired:
        logger.error("✗ SoapySDRUtil --probe timed out")
        return False
    except Exception as e:
        logger.error(f"✗ Error running SoapySDRUtil --probe: {e}")
        return False


def test_quick_capture():
    """Test 5 second capture on 156.800 MHz (Channel 16)"""
    try:
        logger.info("Testing 5 second capture on 156.800 MHz...")

        # Initialize SDRplay interface
        sdr_interface = SDRPlayInterface()

        # Configure for maritime Channel 16
        frequency = 156.800e6  # 156.800 MHz
        sample_rate = 2.4e6  # 2.4 MHz
        duration = 5.0  # 5 seconds

        logger.info(
            f"Capturing {duration}s at {frequency/1e6:.3f} MHz, {sample_rate/1e6:.1f} MSps"
        )

        # Perform capture
        iq_data = sdr_interface.capture(
            frequency=frequency, sample_rate=sample_rate, duration=duration
        )

        # Basic validation of captured data
        if iq_data is None or len(iq_data) == 0:
            logger.error("✗ No IQ data captured")
            return False

        # Check data statistics
        samples_expected = int(sample_rate * duration)
        samples_actual = len(iq_data)

        logger.info(f"Expected samples: {samples_expected}")
        logger.info(f"Actual samples: {samples_actual}")

        if samples_actual < samples_expected * 0.9:  # Allow 10% tolerance
            logger.warning(
                f"⚠ Sample count lower than expected ({samples_actual} < {samples_expected * 0.9:.0f})"
            )

        # Check signal power
        power_db = 10 * np.log10(np.mean(np.abs(iq_data) ** 2) + 1e-12)
        logger.info(f"Average signal power: {power_db:.1f} dB")

        # Basic sanity checks
        if np.all(iq_data == 0):
            logger.error("✗ All samples are zero - no signal captured")
            return False

        if np.isnan(iq_data).any() or np.isinf(iq_data).any():
            logger.error("✗ Invalid samples detected (NaN or Inf)")
            return False

        logger.info("✓ Quick capture successful")
        return True

    except Exception as e:
        logger.error(f"✗ Error during quick capture: {e}")
        return False


def main():
    """Main validation routine"""
    logger.info("=== SDRplay Maritime Validation (Stage 1) ===")

    success = True

    # Test 1: SoapySDR find
    logger.info("\n--- Test 1: SoapySDR Device Discovery ---")
    if not run_soapysdr_find():
        success = False

    # Test 2: SoapySDR probe
    logger.info("\n--- Test 2: SoapySDR Device Probe ---")
    if not run_soapysdr_probe():
        success = False

    # Test 3: Quick capture
    logger.info("\n--- Test 3: Quick Maritime Capture ---")
    if not test_quick_capture():
        success = False

    # Final result
    logger.info("\n=== Validation Results ===")
    if success:
        logger.info("✓ All tests passed - SDRplay maritime setup validated")
        return 0
    else:
        logger.error("✗ One or more tests failed - check hardware and configuration")
        return 1


if __name__ == "__main__":
    sys.exit(main())
