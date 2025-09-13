#!/usr/bin/env python3
"""
Offline Signal Analysis Toolkit
Process captured IQ files without live signal
"""

import os
import numpy as np
from scipy import signal
from scipy.io import wavfile
import matplotlib.pyplot as plt

print("="*60)
print("   🔬 OFFLINE SIGNAL ANALYSIS TOOLKIT")
print("   📍 Processing captured data from Valletta")
print("="*60)

# List all captured files
captures = []
for file in os.listdir('/tmp'):
    if file.endswith('.iq'):
        size_mb = os.path.getsize(f'/tmp/{file}') / 1e6
        captures.append((file, size_mb))

if captures:
    print(f"\n📊 Found {len(captures)} captured files to analyze:")
    print("-" * 40)
    for file, size in sorted(captures, key=lambda x: x[1], reverse=True):
        print(f"   {file:<40} {size:6.1f} MB")
    
    print("\n🎯 ANALYSIS CAPABILITIES:")
    print("   1. Signal classification (FM/AM/Digital)")
    print("   2. Frequency offset detection")
    print("   3. Modulation identification")
    print("   4. Power spectrum analysis")
    print("   5. Voice activity detection")
    print("   6. Digital protocol identification")
    
    print("\n💡 We can develop WITHOUT live signal:")
    print("   • Build AIS decoder for ship data")
    print("   • Create ACARS parser for aircraft")
    print("   • Develop ML classifier for signals")
    print("   • Build waterfall display")
    print("   • Create protocol analyzers")
    print("   • Develop language detection")
else:
    print("\n⚠️ No captured files found in /tmp/")
    print("   Next rooftop session: capture more data!")

print("\n🔥 Ready to continue SIGINT development offline!")
