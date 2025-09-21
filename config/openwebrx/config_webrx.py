# Kenneth - RF Forensics Configuration for Malta
# OpenWebRX+ Configuration
# Mission: Catching Bad Actors | Helping Those in Distress

from kenneth_waterfall_colors import KENNETH_EMERGENCY

receivers = {
    "Kenneth_Malta_HackRF": {
        "type": "hackrf",
        "ppm": 0,
        "device": "driver=hackrf,serial=0000000000000000457863c82e2a5353",  # Specific HackRF serial
        "rf_gain": 20,  # HackRF RF gain (0-40)
        "if_gain": 20,  # HackRF IF gain (0-40)
        "bb_gain": 20,  # HackRF baseband gain (0-62)
        "services": ["ais", "pocsag", "dsc"],  # Aligned with OpenWebRX+ supported modules
        "profiles": {
            "Marine_Emergency": {
                "name": "Marine VHF Emergency",
                "center_freq": 156800000,  # Channel 16
                "samp_rate": 2400000,
                "start_freq": 156800000,
                "start_mod": "nfm",
                "waterfall_auto_level_margin": 10
            },
            "Aviation_Emergency": {
                "name": "Aviation Emergency",
                "center_freq": 121500000,
                "samp_rate": 2400000,
                "start_freq": 121500000,
                "start_mod": "am",
                "waterfall_auto_level_margin": 10
            },
            "Malta_FM": {
                "name": "Malta FM Radio",
                "center_freq": 103700000,  # Magic Malta
                "samp_rate": 2400000,
                "start_freq": 103700000,
                "start_mod": "wfm",
                "waterfall_auto_level_margin": 10
            },
            "Wide_Scan": {
                "name": "Wide Band Scan",
                "center_freq": 145000000,
                "samp_rate": 10000000,  # Practical default (10MHz) for stable operation
                "start_freq": 145000000,
                "start_mod": "usb",
                "waterfall_auto_level_margin": 10
                # Note: Maximum HackRF rate is 20MHz but may cause USB bandwidth issues
                # Use --max-rate flag in launcher for 20MHz when specifically needed
            }
        }
    }
}

# General settings
general_settings = {
    "receiver_name": "Kenneth RF Forensics - Malta",
    "receiver_location": "Victoria, Gozo, Malta",
    "receiver_coordinates": [36.0444, 14.2401],  # Gozo coordinates
    "receiver_admin": "Kenneth Project",
    "receiver_description": "Mission-Critical RF Monitoring - Mediterranean",
    "photo_title": "Kenneth - Catching Bad Guys | Saving Lives",
    "photo_description": "RF Digital Forensics Platform"
}

# Recording settings for forensic evidence capture
recording_enabled = True
recording_dir = "/Users/matt/Documents/projects/RF-Digital-Forensics-Toolkit/captures"
recording_format = "cf32"  # Complex float32 for IQ data
recording_metadata = True  # Include timestamp and frequency metadata
recording_compression = "gzip"  # Compress recordings to save space

# Advanced recording settings
recording_auto_level = True  # Automatic gain control for recordings
recording_quality = "high"  # High quality for forensic evidence
recording_max_file_size = "100M"  # Split large recordings
recording_retention_days = 30  # Keep recordings for 30 days
recording_naming_scheme = "kenneth_%Y%m%d_%H%M%S_%freq"  # Timestamp + frequency

# Waterfall settings with Kenneth mission-aware colors
waterfall_scheme = KENNETH_EMERGENCY  # Kenneth emergency detection colors
waterfall_min_level = -120
waterfall_max_level = -20
waterfall_auto_level_default_mode = "continuous"

# Audio settings
audio_compression = "none"  # We want raw audio for forensics
fft_fps = 30
fft_size = 8192
fft_overlap_factor = 0.5

# Server settings
server_hostname = "localhost"
web_port = 8073
max_clients = 10

# Map settings (optional)
map_position_retention_time = 2 * 60 * 60  # 2 hours
