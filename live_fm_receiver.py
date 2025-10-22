#!/usr/bin/env python3
"""
Live FM Radio Receiver using HackRF
Captures and plays FM radio in real-time
"""

import queue
import subprocess
import sys
import threading
import time

import numpy as np
from scipy import signal as scipy_signal


def fm_demodulate(iq_data, sample_rate):
    """Simple FM demodulation"""
    # Convert to complex
    iq_complex = iq_data[0::2] + 1j * iq_data[1::2]

    # Compute instantaneous phase
    phase = np.unwrap(np.angle(iq_complex))

    # Differentiate to get frequency
    freq = np.diff(phase) * sample_rate / (2 * np.pi)

    # Pad to match original length
    freq = np.concatenate([freq, [freq[-1]]])

    # Low-pass filter and decimate to audio rate
    decimation = int(sample_rate / 48000)
    if decimation > 1:
        freq = scipy_signal.decimate(freq, decimation, ftype="fir")

    # Normalize
    freq = freq / np.max(np.abs(freq)) * 0.5

    return (freq * 32767).astype(np.int16)


def capture_thread(freq, q):
    """Thread to capture IQ data from HackRF"""
    cmd = [
        "hackrf_transfer",
        "-r",
        "-",  # Output to stdout
        "-f",
        str(int(freq * 1e6)),
        "-s",
        "2000000",
        "-l",
        "32",
        "-g",
        "20",
        "-a",
        "1",  # Enable amplifier
    ]

    print(f"📻 Tuning to {freq} MHz...")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    try:
        while True:
            # Read chunks of IQ data
            chunk = proc.stdout.read(262144)  # 128KB chunks
            if not chunk:
                break
            q.put(np.frombuffer(chunk, dtype=np.int8))
    except KeyboardInterrupt:
        proc.terminate()
    finally:
        proc.wait()


def play_thread(q):
    """Thread to demodulate and play audio"""
    play_proc = None

    try:
        while True:
            try:
                iq_chunk = q.get(timeout=1)

                # Demodulate
                audio = fm_demodulate(iq_chunk, 2000000)

                # Start play process if not running
                if play_proc is None or play_proc.poll() is not None:
                    play_proc = subprocess.Popen(
                        [
                            "play",
                            "-t",
                            "raw",
                            "-r",
                            "48000",
                            "-b",
                            "16",
                            "-c",
                            "1",
                            "-e",
                            "signed",
                            "-",
                        ],
                        stdin=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                    )

                # Send audio to player
                if play_proc and play_proc.stdin:
                    try:
                        play_proc.stdin.write(audio.tobytes())
                        play_proc.stdin.flush()
                    except BrokenPipeError:
                        play_proc = None

            except queue.Empty:
                continue
            except Exception as e:
                print(f"Audio error: {e}")

    except KeyboardInterrupt:
        if play_proc:
            play_proc.terminate()


def main():
    if len(sys.argv) > 1:
        freq = float(sys.argv[1])
    else:
        freq = 103.7  # Default to Magic Malta

    print("=" * 50)
    print("    🎵 LIVE FM RADIO RECEIVER")
    print("=" * 50)
    print(f"Frequency: {freq} MHz")
    print("Press Ctrl+C to stop\n")

    # Create queue for IQ data
    q = queue.Queue(maxsize=10)

    # Start capture and playback threads
    cap_thread = threading.Thread(target=capture_thread, args=(freq, q))
    play_thread_obj = threading.Thread(target=play_thread, args=(q,))

    cap_thread.daemon = True
    play_thread_obj.daemon = True

    cap_thread.start()
    play_thread_obj.start()

    try:
        while True:
            time.sleep(1)
            print(f"🎵 Playing {freq} MHz... Queue: {q.qsize()}/10", end="\r")
    except KeyboardInterrupt:
        print("\n\n✅ Stopped")
        sys.exit(0)


if __name__ == "__main__":
    main()
