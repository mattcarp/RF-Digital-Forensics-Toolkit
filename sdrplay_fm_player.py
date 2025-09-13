#!/usr/bin/env python3
"""
SDRplay FM Radio Player using rtl_tcp bridge
Works by using SDR++ as a bridge to stream IQ data
"""

import subprocess
import time
import sys
import socket
import numpy as np
import threading
import pyaudio

class SDRplayFMPlayer:
    def __init__(self):
        self.running = False
        self.audio = pyaudio.PyAudio()
        self.audio_stream = None
        
    def demodulate_fm(self, iq_data):
        """Simple FM demodulation"""
        # Calculate phase
        phase = np.angle(iq_data)
        # Frequency is the derivative of phase
        freq = np.diff(np.unwrap(phase))
        # Normalize
        audio = freq / np.pi
        return audio
        
    def play_fm_tcp(self, frequency_mhz=89.7, tcp_port=7356):
        """Connect to SDR++ TCP server and play FM audio"""
        print(f"📻 Tuning to {frequency_mhz} MHz...")
        
        try:
            # Connect to SDR++ TCP server
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect(('localhost', tcp_port))
            print("✅ Connected to SDR++ TCP server")
            
            # Setup audio output
            self.audio_stream = self.audio.open(
                format=pyaudio.paFloat32,
                channels=1,
                rate=48000,
                output=True
            )
            
            buffer_size = 8192
            self.running = True
            
            print("🎵 Playing FM radio...")
            print("   Press Ctrl+C to stop")
            
            while self.running:
                # Read IQ data from TCP
                data = sock.recv(buffer_size * 8)  # Complex float32 = 8 bytes
                if not data:
                    break
                    
                # Convert to complex IQ
                iq_array = np.frombuffer(data, dtype=np.complex64)
                
                # Demodulate FM
                audio_data = self.demodulate_fm(iq_array)
                
                # Play audio
                if len(audio_data) > 0:
                    # Resample/decimate if needed
                    audio_float = audio_data.astype(np.float32)
                    self.audio_stream.write(audio_float.tobytes())
                    
        except socket.error as e:
            print(f"❌ TCP connection failed: {e}")
            print("\n📡 Make sure SDR++ is running with:")
            print("   1. Network sink enabled")
            print("   2. Mode: TCP")
            print(f"   3. Port: {tcp_port}")
            print("   4. Stream: IQ")
        except KeyboardInterrupt:
            print("\n⏹️  Stopping...")
        finally:
            self.running = False
            sock.close()
            if self.audio_stream:
                self.audio_stream.close()
            self.audio.terminate()
            
    def launch_sdrpp_configured(self):
        """Launch SDR++ with instructions"""
        print("\n📡 Setting up SDR++ for TCP streaming...")
        print("=" * 60)
        
        # Launch SDR++
        sdrpp_path = "/Users/mattcarp/Documents/projects/RF-Digital-Forensics-Toolkit/SDR++.app"
        subprocess.Popen(['open', sdrpp_path])
        
        print("\n📋 Configure SDR++ as follows:")
        print("\n1. SOURCE SETUP:")
        print("   - Source: SDRplay")
        print("   - Click play ▶️")
        print("")
        print("2. FREQUENCY:")
        print("   - Tune to: 89.7 MHz (Bay Radio)")
        print("   - Mode: WFM")
        print("")
        print("3. NETWORK SINK (for programmatic access):")
        print("   - Go to: Module Manager")
        print("   - Enable: Network Sink")
        print("   - In Network Sink panel:")
        print("     • Mode: TCP")
        print("     • Port: 7356")
        print("     • Stream: IQ")
        print("     • Click 'Start'")
        print("")
        print("4. AUDIO (if you want direct playback):")
        print("   - Enable audio sink")
        print("   - Select your output device")
        print("=" * 60)
        
def main():
    print("=" * 60)
    print("🎵 SDRplay FM Player")
    print("=" * 60)
    
    player = SDRplayFMPlayer()
    
    print("\nOptions:")
    print("1. Launch SDR++ with setup instructions")
    print("2. Connect to existing SDR++ TCP stream")
    print("3. Direct playback (launches SDR++)")
    
    choice = input("\nChoice (1-3): ").strip()
    
    if choice == "1":
        player.launch_sdrpp_configured()
    elif choice == "2":
        player.play_fm_tcp()
    else:
        player.launch_sdrpp_configured()
        time.sleep(5)
        print("\n🔌 Attempting to connect...")
        player.play_fm_tcp()

if __name__ == "__main__":
    main()
