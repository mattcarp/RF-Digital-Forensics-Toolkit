#!/usr/bin/env python3
"""
Malta Maritime Frequencies Reference
Complete list of maritime VHF frequencies for Malta/Mediterranean region
"""

def print_malta_maritime_frequencies():
    """Print complete Malta maritime frequency list"""

    print("=" * 70)
    print("🇲🇹 MALTA MARITIME VHF FREQUENCIES")
    print("🌊 Mediterranean Sea - RF Digital Forensics Toolkit")
    print("📍 Location: Malta")
    print("=" * 70)

    frequencies = {
        "🚨 EMERGENCY & DISTRESS": {
            "156.800": "Channel 16 - International Emergency/Distress (MANDATORY MONITOR)",
            "156.525": "Channel 70 - Digital Selective Calling (DSC)",
        },

        "🚢 MALTA AUTHORITIES": {
            "157.100": "Channel 22A - Malta Coast Guard Working Channel",
            "157.175": "Channel 23 - Malta Rescue Coordination Centre (RCC)",
            "156.850": "Channel 17 - Malta Port Control",
            "161.775": "Malta Search & Rescue Operations",
        },

        "⚓ MALTA PORT OPERATIONS": {
            "156.400": "Channel 8 - Malta Grand Harbour/Marsamxett",
            "156.500": "Channel 10 - Malta Commercial Ports",
            "157.050": "Channel 21 - Malta Port Operations",
            "156.200": "Channel 4 - Malta Valletta Port",
        },

        "🧭 SHIP-TO-SHIP NAVIGATION": {
            "156.650": "Channel 13 - Bridge-to-Bridge Navigation",
            "156.300": "Channel 6 - Ship Safety Communications",
            "156.450": "Channel 9 - Commercial Calling",
            "156.750": "Channel 15 - Ship Operations",
        },

        "🌊 MEDITERRANEAN REGIONAL": {
            "156.200": "Channel 4 - Mediterranean Coast Stations",
            "157.000": "Channel 20 - Port Operations Mediterranean",
            "161.975": "Mediterranean Weather Broadcasts",
            "156.550": "Channel 11 - Mediterranean Traffic",
        },

        "📡 SPECIAL SERVICES": {
            "0.518": "NAVTEX Maritime Safety (AM mode) - 518 kHz",
            "161.800": "WX1 - Weather Channel 1",
            "162.400": "WX2 - Weather Channel 2",
            "161.650": "Port State Control Communications",
        }
    }

    for category, freqs in frequencies.items():
        print(f"\n{category}")
        print("-" * 50)
        for freq, description in freqs.items():
            freq_float = float(freq)
            if freq_float < 1:  # kHz frequency
                freq_khz = freq_float * 1000
                print(f"  {freq_khz:7.0f} kHz - {description}")
            else:  # MHz frequency
                freq_hz = freq_float * 1e6
                print(f"  {freq:>7} MHz ({freq_hz:>11.0f} Hz) - {description}")

    print("\n" + "=" * 70)
    print("🎯 PRIORITY FREQUENCIES FOR MALTA:")
    print("=" * 70)
    print("1. 156.800 MHz - Channel 16 Emergency (MONITOR ALWAYS)")
    print("2. 157.100 MHz - Malta Coast Guard Working")
    print("3. 156.850 MHz - Malta Port Control")
    print("4. 156.650 MHz - Ship Bridge-to-Bridge")
    print("5. 157.175 MHz - Malta Rescue Centre")

    print("\n🔧 SDRconnect Settings:")
    print("- Mode: NFM (Narrow FM)")
    print("- Bandwidth: 12.5 kHz")
    print("- Sample Rate: 2 MHz")
    print("- Start with Channel 16 (156.800 MHz)")

if __name__ == "__main__":
    print_malta_maritime_frequencies()