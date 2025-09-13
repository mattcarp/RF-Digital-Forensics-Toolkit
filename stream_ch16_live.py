#!/usr/bin/env python3
"""
Channel 16 Live Monitor - Walk around with antenna for best signal
Maritime Distress/Calling frequency 156.800 MHz
"""

import subprocess
import numpy as np
import pyaudio
import threading
import queue
import signal
import sys
import time

class CH16Monitor:
    def __init__(self):
        self.running = True
        self.audio_queue = queue.Queue(maxsize=100)
        
        # Audio setup
        self.p = pyaudio.PyAudio()
        self.stream = self.p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=48000,
            output=True,
            frames_per_buffer=4096
        )
        
        # Signal handler for clean exit
        signal.signal(signal.SIGINT, self.signal_handler)
        
    def signal_handler(self, sig, frame):
        print("\n\n🛑 Stopping monitor...")
        self.running = False
        sys.exit(0)
    
    def capture_thread(self):
        """Continuous IQ capture from HackRF"""
        print("📡 Starting HackRF capture...")
        
        cmd = [
            'hackrf_transfer',
            '-r', '-',  # Output to stdout
            '-f', '156800000',  # 156.8 MHz
            '-s', '2000000',    # 2 MSPS
            '-a', '1',          # RF amp on
            '-l', '24',         # LNA gain
            '-g', '20'          # VGA gain
        ]
        
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        
        buffer_size = 262144  # 256KB chunks
        
        while self.running:
            # Read IQ data from HackRF
            iq_raw = process.stdout.read(buffer_size)
            if not iq_raw:
                break
            
            # Convert to numpy array
            iq_bytes = np.frombuffer(iq_raw, dtype=np.uint8)
            
            # Convert to complex IQ
            iq = ((iq_bytes[0::2]-127.5) + 1j*(iq_bytes[1::2]-127.5))/127.5
            
            # FM demodulation
            phase = np.angle(iq)
            audio_fm = np.diff(np.unwrap(phase))
            
            # Simple decimation to 48kHz
            decimation = int(2000000 / 48000)
            audio_decimated = audio_fm[::decimation]
            
            # Normalize and convert to int16
            if np.max(np.abs(audio_decimated)) > 0:
                audio_norm = audio_decimated / np.max(np.abs(audio_decimated))
                audio_int16 = (audio_norm * 20000).astype(np.int16)  # Lower volume
                
                # Queue audio for playback
                try:
                    self.audio_queue.put(audio_int16.tobytes(), block=False)
                except queue.Full:
                    # Drop old audio if queue is full
                    try:
                        self.audio_queue.get_nowait()
                        self.audio_queue.put(audio_int16.tobytes(), block=False)
                    except:
                        pass
        
        process.terminate()
    
    def playback_thread(self):
        """Play demodulated audio"""
        print("🔊 Starting audio playback...")
        
        while self.running:
            try:
                audio_data = self.audio_queue.get(timeout=0.1)
                self.stream.write(audio_data)
            except queue.Empty:
                continue
    
    def signal_strength_thread(self):
        """Show signal strength indicator"""
        while self.running:
            if not self.audio_queue.empty():
                size = self.audio_queue.qsize()
                bars = '█' * min(size//2, 20)
                print(f"\r📶 Signal: [{bars:<20}] Queue: {size:3d}", end='', flush=True)
            time.sleep(0.1)
    
    def run(self):
        """Start monitoring"""
        print("\n" + "="*60)
        print("🚢 CHANNEL 16 LIVE MONITOR")
        print("📡 156.800 MHz - Maritime Distress/Calling")
        print("🎯 Walk around roof for best signal")
        print("="*60)
        print("\nPress Ctrl+C to stop\n")
        
        # Start threads
        capture = threading.Thread(target=self.capture_thread)
        playback = threading.Thread(target=self.playback_thread)
        signal_meter = threading.Thread(target=self.signal_strength_thread)
        
        capture.start()
        playback.start()
        signal_meter.start()
        
        # Wait for threads
        capture.join()
        playback.join()
        
        # Cleanup
        self.stream.stop_stream()
        self.stream.close()
        self.p.terminate()

if __name__ == "__main__":
    # Kill any existing hackrf processes
    subprocess.run(['killall', 'hackrf_transfer'], capture_output=True)
    time.sleep(1)
    
    # Check if pyaudio is available
    try:
        import pyaudio
        monitor = CH16Monitor()
        monitor.run()
    except ImportError:
        print("❌ pyaudio not installed. Using simpler method...")
        
        # Fallback to simple streaming
        print("\n" + "="*60)
        print("🚢 CHANNEL 16 MONITOR (Simple Mode)")
        print("📡 156.800 MHz")
        print("="*60)
        print("\nWalk around with antenna...")
        print("Press Ctrl+C to stop\n")
        
        # Direct pipe to sox
        cmd = "hackrf_transfer -r - -f 156800000 -s 2000000 -a 1 -l 24 -g 20 | sox -t raw -r 2000000 -b 8 -c 2 -e unsigned - -d rate 48000"
        subprocess.run(cmd, shell=True)