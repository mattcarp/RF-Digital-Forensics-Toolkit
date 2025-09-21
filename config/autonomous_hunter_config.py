#!/usr/bin/env python3
"""
Autonomous RF Voice Hunter Configuration System
Centralized configuration for hardware, frequencies, VAD, and session settings
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import json


@dataclass
class HardwareConfig:
    """SDRplay hardware configuration"""

    # SDRplay settings
    use_real_rf: bool = True
    sdr_gain: int = 40
    sample_rate: int = 250000  # 250 kHz bandwidth

    # Hardware validation
    validation_timeout: float = 10.0
    max_retry_attempts: int = 3
    retry_delay: float = 2.0

    # Fallback behavior
    fallback_to_simulation: bool = True
    auto_retry_hardware: bool = True
    retry_interval_minutes: int = 30


@dataclass
class FrequencyConfig:
    """Frequency scanning configuration"""

    # Priority weights for frequency selection
    high_priority_weight: int = 3
    normal_priority_weight: int = 1

    # Maritime frequencies (MHz)
    maritime_frequencies: Dict[str, float] = field(default_factory=lambda: {
        'CH01': 156.050, 'CH04': 156.200, 'CH05': 156.250,
        'CH06': 156.300, 'CH07': 156.350, 'CH08': 156.400,
        'CH09': 156.450, 'CH10': 156.500, 'CH11': 156.550,
        'CH12': 156.600, 'CH13': 156.650, 'CH14': 156.700,
        'CH15': 156.750, 'CH16': 156.800, 'CH17': 156.850,
        'CH18A': 156.900, 'CH19A': 156.950, 'CH20': 157.000,
        'CH21A': 157.050, 'CH22A': 157.100, 'CH23A': 157.150,
        'CH24': 157.200, 'CH25': 157.250, 'CH26': 157.300,
        'CH27': 157.350, 'CH28': 157.400, 'CH67': 156.375,
        'CH68': 156.425, 'CH69': 156.475, 'CH70': 156.525,
        'CH71': 156.575, 'CH72': 156.625, 'CH73': 156.675,
        'CH74': 156.725, 'CH77': 156.875, 'CH78A': 156.925,
        'CH79A': 156.975, 'CH80A': 157.025, 'CH81A': 157.075,
        'CH82A': 157.125, 'CH83A': 157.175, 'CH84': 157.225,
        'CH85': 157.275, 'CH86': 157.325, 'CH87': 157.375,
        'CH88A': 157.425
    })

    # Aviation frequencies (MHz)
    aviation_frequencies: Dict[str, float] = field(default_factory=lambda: {
        'EMERGENCY_121.5': 121.500, 'GUARD_243.0': 243.000,
        'ATC_118.0': 118.000, 'ATC_118.1': 118.100, 'ATC_118.3': 118.300,
        'ATC_118.5': 118.500, 'ATC_118.7': 118.700, 'ATC_118.9': 118.900,
        'ATC_119.1': 119.100, 'ATC_119.3': 119.300, 'ATC_119.5': 119.500,
        'ATC_119.7': 119.700, 'ATC_119.9': 119.900, 'ATC_120.1': 120.100,
        'ATC_120.3': 120.300, 'ATC_120.5': 120.500, 'ATC_120.7': 120.700,
        'ATC_120.9': 120.900, 'GROUND_121.6': 121.600, 'GROUND_121.7': 121.700,
        'GROUND_121.8': 121.800, 'GROUND_121.9': 121.900, 'ATIS_118.25': 118.250,
        'ATIS_126.25': 126.250, 'CTAF_122.9': 122.900, 'UNICOM_122.7': 122.700,
        'UNICOM_122.8': 122.800, 'UNICOM_123.0': 123.000, 'AIR2AIR_122.75': 122.750,
        'AIR2AIR_123.45': 123.450, 'FSS_122.0': 122.000, 'FSS_122.2': 122.200,
        'FSS_122.3': 122.300, 'FSS_122.4': 122.400, 'FSS_122.5': 122.500,
        'FSS_122.6': 122.600, 'MULTICOM_122.925': 122.925, 'COMPANY_129.4': 129.400,
        'COMPANY_130.0': 130.000, 'COMPANY_131.8': 131.800
    })

    # High priority channels
    high_priority_maritime: List[str] = field(default_factory=lambda: [
        'CH16', 'CH13', 'CH09', 'CH22A', 'CH21A'
    ])

    high_priority_aviation: List[str] = field(default_factory=lambda: [
        'EMERGENCY_121.5', 'GUARD_243.0', 'ATC_118.1', 'ATC_119.1', 'CTAF_122.9'
    ])

    # Digital-only channels (skip VAD)
    digital_only_channels: List[str] = field(default_factory=lambda: [
        'CH70'  # DSC - Digital Selective Calling
    ])


@dataclass
class VADConfig:
    """Voice Activity Detection configuration"""

    # Detection thresholds
    voice_threshold: float = 0.12
    digital_signal_threshold: float = 0.01

    # Sample durations
    quick_sample_duration: int = 8      # Quick voice detection
    extended_capture_duration: int = 60  # Extended capture when voice found
    monitoring_sample_duration: int = 10 # Continued monitoring

    # Voice detection parameters
    voice_freq_min: int = 300          # Hz
    voice_freq_max: int = 3400         # Hz
    modulation_weight: float = 1.0
    spectral_weight: float = 2.5
    energy_weight: float = 1.5
    zcr_weight: float = 0.5

    # Monitoring behavior
    lock_extension_time: int = 30      # Extra time after voice stops
    max_quiet_periods: int = 3         # Before abandoning frequency
    quiet_period_duration: int = 10    # Seconds per quiet period


@dataclass
class SessionConfig:
    """Autonomous session configuration"""

    # Runtime limits
    max_runtime_hours: float = 12.0
    summary_interval_minutes: int = 30

    # Scanning timing
    pause_between_freqs: float = 3.0   # Seconds between frequency changes
    monitoring_pause: float = 2.0      # Seconds between monitoring samples

    # Output settings
    output_base_dir: str = "rf_captures"
    session_name_prefix: str = "rf_hunt"

    # File organization
    voice_capture_prefix: str = "VOICE_CAPTURE"
    continued_voice_prefix: str = "VOICE_CONTINUED"
    monitor_prefix: str = "VOICE_MONITOR"

    # ElevenLabs processing
    enable_elevenlabs_processing: bool = True
    require_elevenlabs_api_key: bool = False


@dataclass
class ErrorHandlingConfig:
    """Error handling and recovery configuration"""

    # Error recovery behavior
    max_consecutive_errors: int = 10
    error_retry_delay: float = 5.0

    # Hardware failure handling
    hardware_fail_threshold: int = 5   # Failures before disabling hardware
    hardware_retry_interval: int = 300 # Seconds before retrying hardware

    # Fallback behavior
    continue_on_hardware_failure: bool = True
    simulation_fallback_enabled: bool = True

    # Logging
    log_errors_to_file: bool = True
    verbose_error_logging: bool = True


@dataclass
class AutonomousHunterConfig:
    """Complete configuration for Autonomous RF Voice Hunter"""

    hardware: HardwareConfig = field(default_factory=HardwareConfig)
    frequencies: FrequencyConfig = field(default_factory=FrequencyConfig)
    vad: VADConfig = field(default_factory=VADConfig)
    session: SessionConfig = field(default_factory=SessionConfig)
    error_handling: ErrorHandlingConfig = field(default_factory=ErrorHandlingConfig)


class ConfigManager:
    """Configuration manager with file persistence"""

    def __init__(self, config_file: Optional[Path] = None):
        self.config_file = config_file or Path("config/autonomous_hunter.json")
        self._config = None

    def load_config(self) -> AutonomousHunterConfig:
        """Load configuration from file or create default"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    config_data = json.load(f)

                # Convert flat JSON structure back to nested config
                self._config = self._dict_to_config(config_data)
                print(f"✅ Configuration loaded from {self.config_file}")

            except Exception as e:
                print(f"⚠️  Failed to load config from {self.config_file}: {e}")
                print("   Using default configuration")
                self._config = AutonomousHunterConfig()
        else:
            print(f"📝 Creating default configuration at {self.config_file}")
            self._config = AutonomousHunterConfig()
            self.save_config()

        return self._config

    def save_config(self):
        """Save current configuration to file"""
        if self._config is None:
            self._config = AutonomousHunterConfig()

        # Ensure config directory exists
        self.config_file.parent.mkdir(parents=True, exist_ok=True)

        try:
            config_data = self._config_to_dict(self._config)

            with open(self.config_file, 'w') as f:
                json.dump(config_data, f, indent=2, sort_keys=True)

            print(f"✅ Configuration saved to {self.config_file}")

        except Exception as e:
            print(f"❌ Failed to save config to {self.config_file}: {e}")

    def _config_to_dict(self, config: AutonomousHunterConfig) -> dict:
        """Convert config dataclass to dictionary for JSON serialization"""
        return {
            'hardware': {
                'use_real_rf': config.hardware.use_real_rf,
                'sdr_gain': config.hardware.sdr_gain,
                'sample_rate': config.hardware.sample_rate,
                'validation_timeout': config.hardware.validation_timeout,
                'max_retry_attempts': config.hardware.max_retry_attempts,
                'retry_delay': config.hardware.retry_delay,
                'fallback_to_simulation': config.hardware.fallback_to_simulation,
                'auto_retry_hardware': config.hardware.auto_retry_hardware,
                'retry_interval_minutes': config.hardware.retry_interval_minutes
            },
            'frequencies': {
                'high_priority_weight': config.frequencies.high_priority_weight,
                'normal_priority_weight': config.frequencies.normal_priority_weight,
                'maritime_frequencies': config.frequencies.maritime_frequencies,
                'aviation_frequencies': config.frequencies.aviation_frequencies,
                'high_priority_maritime': config.frequencies.high_priority_maritime,
                'high_priority_aviation': config.frequencies.high_priority_aviation,
                'digital_only_channels': config.frequencies.digital_only_channels
            },
            'vad': {
                'voice_threshold': config.vad.voice_threshold,
                'digital_signal_threshold': config.vad.digital_signal_threshold,
                'quick_sample_duration': config.vad.quick_sample_duration,
                'extended_capture_duration': config.vad.extended_capture_duration,
                'monitoring_sample_duration': config.vad.monitoring_sample_duration,
                'voice_freq_min': config.vad.voice_freq_min,
                'voice_freq_max': config.vad.voice_freq_max,
                'modulation_weight': config.vad.modulation_weight,
                'spectral_weight': config.vad.spectral_weight,
                'energy_weight': config.vad.energy_weight,
                'zcr_weight': config.vad.zcr_weight,
                'lock_extension_time': config.vad.lock_extension_time,
                'max_quiet_periods': config.vad.max_quiet_periods,
                'quiet_period_duration': config.vad.quiet_period_duration
            },
            'session': {
                'max_runtime_hours': config.session.max_runtime_hours,
                'summary_interval_minutes': config.session.summary_interval_minutes,
                'pause_between_freqs': config.session.pause_between_freqs,
                'monitoring_pause': config.session.monitoring_pause,
                'output_base_dir': config.session.output_base_dir,
                'session_name_prefix': config.session.session_name_prefix,
                'voice_capture_prefix': config.session.voice_capture_prefix,
                'continued_voice_prefix': config.session.continued_voice_prefix,
                'monitor_prefix': config.session.monitor_prefix,
                'enable_elevenlabs_processing': config.session.enable_elevenlabs_processing,
                'require_elevenlabs_api_key': config.session.require_elevenlabs_api_key
            },
            'error_handling': {
                'max_consecutive_errors': config.error_handling.max_consecutive_errors,
                'error_retry_delay': config.error_handling.error_retry_delay,
                'hardware_fail_threshold': config.error_handling.hardware_fail_threshold,
                'hardware_retry_interval': config.error_handling.hardware_retry_interval,
                'continue_on_hardware_failure': config.error_handling.continue_on_hardware_failure,
                'simulation_fallback_enabled': config.error_handling.simulation_fallback_enabled,
                'log_errors_to_file': config.error_handling.log_errors_to_file,
                'verbose_error_logging': config.error_handling.verbose_error_logging
            }
        }

    def _dict_to_config(self, config_data: dict) -> AutonomousHunterConfig:
        """Convert dictionary back to config dataclass"""
        return AutonomousHunterConfig(
            hardware=HardwareConfig(**config_data.get('hardware', {})),
            frequencies=FrequencyConfig(**config_data.get('frequencies', {})),
            vad=VADConfig(**config_data.get('vad', {})),
            session=SessionConfig(**config_data.get('session', {})),
            error_handling=ErrorHandlingConfig(**config_data.get('error_handling', {}))
        )

    @property
    def config(self) -> AutonomousHunterConfig:
        """Get current configuration"""
        if self._config is None:
            return self.load_config()
        return self._config

    def update_hardware(self, **kwargs):
        """Update hardware configuration"""
        if self._config is None:
            self.load_config()

        for key, value in kwargs.items():
            if hasattr(self._config.hardware, key):
                setattr(self._config.hardware, key, value)

        self.save_config()

    def update_vad(self, **kwargs):
        """Update VAD configuration"""
        if self._config is None:
            self.load_config()

        for key, value in kwargs.items():
            if hasattr(self._config.vad, key):
                setattr(self._config.vad, key, value)

        self.save_config()

    def update_session(self, **kwargs):
        """Update session configuration"""
        if self._config is None:
            self.load_config()

        for key, value in kwargs.items():
            if hasattr(self._config.session, key):
                setattr(self._config.session, key, value)

        self.save_config()


def create_default_config_file(config_path: Path = None):
    """Create a default configuration file"""
    if config_path is None:
        config_path = Path("config/autonomous_hunter.json")

    manager = ConfigManager(config_path)
    config = manager.load_config()  # This will create and save default if not exists

    print(f"📝 Default configuration created at {config_path}")
    return config


def load_config_from_env() -> AutonomousHunterConfig:
    """Load configuration with environment variable overrides"""
    manager = ConfigManager()
    config = manager.load_config()

    # Hardware overrides
    if 'RF_USE_REAL_HARDWARE' in os.environ:
        config.hardware.use_real_rf = os.environ['RF_USE_REAL_HARDWARE'].lower() == 'true'

    if 'RF_SDR_GAIN' in os.environ:
        config.hardware.sdr_gain = int(os.environ['RF_SDR_GAIN'])

    # VAD overrides
    if 'RF_VOICE_THRESHOLD' in os.environ:
        config.vad.voice_threshold = float(os.environ['RF_VOICE_THRESHOLD'])

    # Session overrides
    if 'RF_MAX_RUNTIME_HOURS' in os.environ:
        config.session.max_runtime_hours = float(os.environ['RF_MAX_RUNTIME_HOURS'])

    if 'RF_OUTPUT_DIR' in os.environ:
        config.session.output_base_dir = os.environ['RF_OUTPUT_DIR']

    print("✅ Configuration loaded with environment overrides")
    return config


if __name__ == "__main__":
    """Configuration utility"""
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "create":
        # Create default config
        create_default_config_file()
    else:
        # Show current config
        manager = ConfigManager()
        config = manager.load_config()

        print("\n📋 Current Autonomous Hunter Configuration:")
        print("=" * 50)

        print(f"\n🔧 Hardware:")
        print(f"   Real RF: {config.hardware.use_real_rf}")
        print(f"   SDR Gain: {config.hardware.sdr_gain} dB")
        print(f"   Sample Rate: {config.hardware.sample_rate/1000:.0f} kHz")

        print(f"\n🎙️  VAD Settings:")
        print(f"   Voice Threshold: {config.vad.voice_threshold}")
        print(f"   Quick Sample Duration: {config.vad.quick_sample_duration}s")
        print(f"   Extended Capture Duration: {config.vad.extended_capture_duration}s")

        print(f"\n📡 Frequency Settings:")
        print(f"   Maritime Frequencies: {len(config.frequencies.maritime_frequencies)}")
        print(f"   Aviation Frequencies: {len(config.frequencies.aviation_frequencies)}")
        print(f"   High Priority Maritime: {config.frequencies.high_priority_maritime}")
        print(f"   High Priority Aviation: {config.frequencies.high_priority_aviation}")
        print(f"   Digital-Only Channels: {config.frequencies.digital_only_channels}")

        print(f"\n⏱️  Session Settings:")
        print(f"   Max Runtime: {config.session.max_runtime_hours} hours")
        print(f"   Summary Interval: {config.session.summary_interval_minutes} minutes")
        print(f"   Output Directory: {config.session.output_base_dir}")

        print(f"\n🛠️  Error Handling:")
        print(f"   Hardware Failure Threshold: {config.error_handling.hardware_fail_threshold}")
        print(f"   Continue on Hardware Failure: {config.error_handling.continue_on_hardware_failure}")
        print(f"   Simulation Fallback: {config.error_handling.simulation_fallback_enabled}")