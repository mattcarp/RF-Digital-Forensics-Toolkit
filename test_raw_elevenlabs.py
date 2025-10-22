#!/usr/bin/env python3
"""
Test ElevenLabs with RAW RF audio - NO preprocessing!
Let's see if the AI can handle pure RF noise!
"""

import subprocess
from pathlib import Path


def send_raw_to_elevenlabs(input_path: Path, output_path: Path, api_key: str):
    """Send RAW audio directly to ElevenLabs - no preprocessing!"""

    print("🚀 Sending RAW RF audio to ElevenLabs (no preprocessing)...")
    print(f"   Input: {input_path.name}")

    cmd = [
        "curl",
        "-X",
        "POST",
        "https://api.elevenlabs.io/v1/audio-isolation",
        "-H",
        f"xi-api-key: {api_key}",
        "-F",
        f"audio=@{input_path}",
        "-F",
        "file_format=other",
        "-o",
        str(output_path),
        "-s",
        "-w",
        "HTTP Status: %{http_code}\\n",
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stdout)

    if "HTTP Status: 200" in result.stdout and output_path.exists():
        print(f"✓ Success! Saved to: {output_path}")
        return True
    else:
        print("✗ Failed")
        if output_path.exists():
            with open(output_path, "r") as f:
                print(f"Error: {f.read()}")
            output_path.unlink()
        return False


def main():
    api_key = "sk_6030ad06f4e8d0c555b7ff7227c8c6077438c7985cf86ff5"

    output_dir = Path("/private/tmp/elevenlabs_raw_test")
    output_dir.mkdir(exist_ok=True)

    # Test with malta_fm.wav - the one that worked before
    raw_file = Path("/private/tmp/malta_fm.wav")

    if not raw_file.exists():
        print("❌ malta_fm.wav not found!")
        return

    print("=" * 60)
    print("EXPERIMENT: RAW RF AUDIO → ELEVENLABS (NO PREPROCESSING)")
    print("=" * 60)

    # Send RAW audio directly
    raw_output = output_dir / "malta_fm_RAW_to_elevenlabs.mp3"
    if send_raw_to_elevenlabs(raw_file, raw_output, api_key):

        print("\n🔊 COMPARISON TIME!")
        print("-" * 40)

        # Play original
        print("1. ORIGINAL RAW (3 sec):")
        subprocess.run(["play", str(raw_file), "trim", "0", "3"])

        # Play our preprocessed + ElevenLabs version
        preprocessed_elevenlabs = Path(
            "/private/tmp/elevenlabs_processed/malta_fm_final.mp3"
        )
        if preprocessed_elevenlabs.exists():
            print("\n2. WITH OUR PREPROCESSING + ElevenLabs (3 sec):")
            subprocess.run(["play", str(preprocessed_elevenlabs), "trim", "0", "3"])

        # Play RAW → ElevenLabs (no preprocessing)
        print("\n3. RAW → ElevenLabs (NO PREPROCESSING) (3 sec):")
        subprocess.run(["play", str(raw_output), "trim", "0", "3"])

        print("\n" + "=" * 60)
        print("🎯 VERDICT:")
        print("Listen for differences in:")
        print("  • 50Hz power line hum (Malta)")
        print("  • Overall noise floor")
        print("  • Voice clarity")
        print("  • Any artifacts")
        print("=" * 60)


if __name__ == "__main__":
    main()
