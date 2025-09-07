#!/usr/bin/env python3
"""
Quick test of Maltese transcription capabilities
"""
import os
import sys

# Check for API key
if not os.environ.get('OPENAI_API_KEY'):
    print("⚠️  Setting up test environment...")
    print("\nTo run this test, you need to:")
    print("1. Get your OpenAI API key from: https://platform.openai.com/api-keys")
    print("2. Set it in your terminal:")
    print("   export OPENAI_API_KEY='sk-...'")
    print("\n3. Then run:")
    print("   python3 maltese_transcriber.py")
    sys.exit(0)

print("✅ OpenAI API key found!")
print("\n🚀 Ready to test Maltese transcription")
print("\nThe updated script will:")
print("  1. Auto-detect language (Maltese/English/Italian)")
print("  2. Force Maltese transcription")
print("  3. Force English transcription") 
print("  4. Translate everything to English")
print("  5. Detect emergency keywords in ALL languages")
print("  6. Generate intelligence reports")
print("\nRun: python3 maltese_transcriber.py")
