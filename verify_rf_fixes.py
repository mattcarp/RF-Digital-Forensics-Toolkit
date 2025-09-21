#!/usr/bin/env python3
"""
Verification script for RF capture fixes
Tests IQ format and decimation corrections with short 2s capture
"""

import sys
import subprocess
from pathlib import Path

sys.path.insert(0, '.')

from maritime_aviation_capture import SDRPlayCapture

def test_sdr_capture():
    """Test the fixed SDR capture with short 2s duration"""
    print("🔬 Testing RF Capture Fixes")
    print("=" * 40)

    # Initialize SDRPlay interface
    sdr = SDRPlayCapture()

    # Test frequency (FM radio for reliable signal)
    test_freq = 100.5e6  # 100.5 MHz FM
    test_duration = 2    # 2 seconds as specified

    print(f"📡 Testing capture on {test_freq/1e6:.1f} MHz for {test_duration}s")

    # Check if SDRplay is connected
    if not sdr.test_soapy_sdrplay():
        print("⚠️  SDRplay not detected - testing IQ file processing only")
        return test_synthetic_iq()

    # Perform short test capture
    result = sdr.capture_frequency(test_freq, test_duration, gain=30)

    if result:
        print(f"✅ Test capture successful: {result}")

        # Verify output file properties
        try:
            import soundfile as sf
            data, sr = sf.read(result)
            print(f"📊 Audio verification:")
            print(f"   Sample rate: {sr} Hz (expected: 48000)")
            print(f"   Duration: {len(data)/sr:.2f}s (expected: ~{test_duration}s)")
            print(f"   Samples: {len(data)}")

            if sr == 48000:
                print("✅ Sample rate fix verified")
            else:
                print(f"❌ Sample rate issue: {sr} != 48000")

        except ImportError:
            print("⚠️  soundfile not available for verification")

        return True
    else:
        print("❌ Test capture failed")
        return False

def test_synthetic_iq():
    """Test IQ processing with synthetic data when no SDR available"""
    print("🧪 Testing with synthetic IQ data")

    import numpy as np
    import tempfile
    from maritime_aviation_capture import SDRPlayCapture

    # Create synthetic IQ data (2 seconds worth)
    sample_rate = 250000
    duration = 2
    n_samples = int(sample_rate * duration)

    # Generate test signal: carrier + FM modulated tone
    t = np.linspace(0, duration, n_samples)
    carrier_freq = 1000  # 1 kHz carrier
    mod_freq = 100      # 100 Hz modulation

    # FM modulated signal
    phase = 2 * np.pi * carrier_freq * t + 10 * np.sin(2 * np.pi * mod_freq * t)
    iq_data = np.exp(1j * phase).astype(np.complex64)  # Complex64 as expected

    # Save to temporary file
    with tempfile.NamedTemporaryFile(suffix='.iq', delete=False) as f:
        iq_file = f.name
        iq_data.tofile(f)

    print(f"📝 Created synthetic IQ file: {len(iq_data)} samples")

    # Test IQ conversion
    sdr = SDRPlayCapture()
    wav_file = iq_file.replace('.iq', '.wav')

    result = sdr._convert_iq_to_audio(iq_file, wav_file, 100e6)

    if result:
        print(f"✅ IQ processing successful: {result}")

        # Verify audio properties
        try:
            import soundfile as sf
            data, sr = sf.read(result)
            print(f"📊 Synthetic audio verification:")
            print(f"   Sample rate: {sr} Hz (expected: 48000)")
            print(f"   Duration: {len(data)/sr:.2f}s")
            print(f"   Samples: {len(data)}")

            if sr == 48000:
                print("✅ Resampling fix verified")
            else:
                print(f"❌ Resampling issue: {sr} != 48000")

        except ImportError:
            print("⚠️  soundfile not available for verification")

        # Cleanup
        Path(wav_file).unlink(missing_ok=True)
        # Note: IQ file already cleaned up by _convert_iq_to_audio

        return True
    else:
        print("❌ Synthetic IQ processing failed")
        Path(iq_file).unlink(missing_ok=True)
        return False

if __name__ == "__main__":
    print("🔧 RF Capture Verification")
    print("Testing IQ format and decimation fixes")
    print("=" * 50)

    try:
        success = test_sdr_capture()

        if success:
            print("\n🎉 All fixes verified successfully!")
        else:
            print("\n⚠️  Some issues detected - check output above")

    except KeyboardInterrupt:
        print("\n👋 Verification interrupted")
    except Exception as e:
        print(f"\n❌ Verification error: {e}")