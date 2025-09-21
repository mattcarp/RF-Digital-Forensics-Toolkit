# Kenneth Mission-Aware Waterfall Color Schemes
# Optimized for emergency detection and threat identification
# Mission: Catching Bad Actors | Helping Those in Distress

# Emergency Detection Color Scheme
# Designed for maximum visibility of emergency frequencies and unusual signals
KENNETH_EMERGENCY = [
    "#000000",  # Black - No signal / background noise
    "#1a237e",  # Deep blue - Low level signals
    "#f44336",  # Red - Medium level signals (attention)
    "#ffeb3b",  # Yellow - High level signals (alert)
    "#ffffff"   # White - Maximum signal strength (emergency)
]

# Maritime Operations Color Scheme
# Optimized for marine VHF monitoring and AIS detection
KENNETH_MARITIME = [
    "#000051",  # Deep navy - Background
    "#1565c0",  # Ocean blue - Low signals
    "#26a69a",  # Teal - VHF marine bands
    "#ffc107",  # Amber - Active communications
    "#ff5722"   # Orange - Emergency/distress
]

# Aviation Color Scheme
# Optimized for aviation band monitoring and emergency detection
KENNETH_AVIATION = [
    "#0d47a1",  # Deep sky blue - Background
    "#1976d2",  # Blue - Low level
    "#43a047",  # Green - Normal aviation traffic
    "#ff9800",  # Orange - Control frequencies
    "#d32f2f"   # Red - Emergency/guard frequencies
]

# Wide Band Surveillance Color Scheme
# General purpose surveillance with threat emphasis
KENNETH_SURVEILLANCE = [
    "#212121",  # Dark grey - Background
    "#424242",  # Medium grey - Noise floor
    "#2196f3",  # Blue - Normal signals
    "#ff9800",  # Orange - Interesting signals
    "#f44336"   # Red - High priority/threat signals
]

# Default scheme mapping
DEFAULT_SCHEME = KENNETH_EMERGENCY

# Color scheme metadata
SCHEME_INFO = {
    "KENNETH_EMERGENCY": {
        "name": "Kenneth Emergency Detection",
        "description": "High-contrast scheme optimized for emergency signal detection",
        "best_for": ["Emergency monitoring", "Distress signal detection", "General surveillance"]
    },
    "KENNETH_MARITIME": {
        "name": "Kenneth Maritime Operations",
        "description": "Marine-optimized colors for VHF and AIS monitoring",
        "best_for": ["Marine VHF", "AIS tracking", "Coast guard monitoring"]
    },
    "KENNETH_AVIATION": {
        "name": "Kenneth Aviation Monitoring",
        "description": "Aviation band optimized colors for air traffic monitoring",
        "best_for": ["Air traffic control", "Emergency aviation frequencies", "Aircraft tracking"]
    },
    "KENNETH_SURVEILLANCE": {
        "name": "Kenneth Wide Band Surveillance",
        "description": "General purpose surveillance with threat emphasis",
        "best_for": ["Wide band scanning", "Threat detection", "Unknown signal analysis"]
    }
}

def get_scheme_by_frequency(frequency_hz):
    """
    Returns the most appropriate color scheme for a given frequency.

    Args:
        frequency_hz: Frequency in Hz

    Returns:
        List of color values for waterfall display
    """
    freq_mhz = frequency_hz / 1e6

    # Maritime VHF band (156-174 MHz)
    if 156 <= freq_mhz <= 174:
        return KENNETH_MARITIME

    # Aviation band (108-137 MHz)
    elif 108 <= freq_mhz <= 137:
        return KENNETH_AVIATION

    # Emergency/default for all other frequencies
    else:
        return KENNETH_EMERGENCY

def get_all_schemes():
    """Returns dictionary of all available color schemes."""
    return {
        "KENNETH_EMERGENCY": KENNETH_EMERGENCY,
        "KENNETH_MARITIME": KENNETH_MARITIME,
        "KENNETH_AVIATION": KENNETH_AVIATION,
        "KENNETH_SURVEILLANCE": KENNETH_SURVEILLANCE
    }