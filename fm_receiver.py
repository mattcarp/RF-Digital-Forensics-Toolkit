#!/usr/bin/env python3
"""
Simple FM Radio Receiver for HackRF One
No GQRX bullshit - just pure Python signal processing
"""

import numpy as np
import subprocess
import sys
import signal
import pyaudio
from scipy import signal as scipy_signal

# Configuration
FREQUENCY = 103.7e6  # Magic Malta FM - strong signal in Valletta
SAMPLE_RATE = 2e6   # 2 MHz sample rate
AUDIO_RATE = 48000   # Audio output rate
GAIN = 40            # LNA gain

class FMReceiver:
    def __init__(self, frequency, sample_rate=2e6):
        self.frequency = frequency
        self.sample_rate = sample_rate
        self.audio_rate = AUDIO_RATE
        
        # Audio output setup
        self.audio = pyaudio.PyAudio()
        self.audio_stream = self.audio.open(
            format=pyaudio.paFloat32,
            channels=1,
            rate=self.audio_rate,
            output=True,
            frames_per_buffer=1024
        )
        
        print(f"🎧 Tuning to {frequency/1e6:.1f} MHz...")
        print(f"📡 Magic Malta should be loud and clear in Valletta!")
        
    def demodulate_fm(self, iq_data):
        """Simple FM demodulation"""
        # Calculate phase difference (frequency)
        phase = np.angle(iq_data)
        freq = np.diff(np.unwrap(phase))
        
        # Decimate to audio rate
        decimation = int(self.sample_rate / self.audio_rate)
        audio = scipy_signal.decimate(freq, decimation)
        
        # Normalize and remove DC
        audio = audio - np.mean(audio)
        audio = audio / (np.max(np.abs(audio)) + 1e-6)
        
        return audio.astype(np.float32)
    
    def process_samples(self, raw_bytes):
        """Process raw IQ samples from HackRF"""
        # Convert 8-bit signed to complex float
        iq = np.frombuffer(raw_bytes, dtype=np.int8).astype(np.float32) / 128.0
        iq_complex = iq[0::2] + 1j * iq[1::2]
        
        # FM demodulation
        audio = self.demodulate_fm(iq_complex)
        
        # Play audio
        self.audio_stream.write(audio.tobytes())
        
    def cleanup(self):
        self.audio_stream.stop_stream()
        self.audio_stream.close()
        self.audio.terminate()

def main():
    receiver = FMReceiver(FREQUENCY)
    
    # Start HackRF streaming
    cmd = [
        'hackrf_transfer',
        '-r', '-',  # Receive to stdout
        '-f', str(int(FREQUENCY)),
        '-s', str(int(SAMPLE_RATE)),
        '-a', '1',  # Enable amp
        '-l', str(GAIN),
        '-g', '20'
    ]
    
    print("📻 Starting HackRF stream...")
    print("Press Ctrl+C to stop")
    
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        
        while True:
            # Read chunks of IQ data
            chunk = proc.stdout.read(int(SAMPLE_RATE * 0.1))  # 100ms chunks
            if not chunk:
                break
            receiver.process_samples(chunk)
            
    except KeyboardInterrupt:
        print("\n✋ Stopping...")
    finally:
        proc.terminate()
        receiver.cleanup()
        print("👋 Au revoir!")

if __name__ == "__main__":
    main()
