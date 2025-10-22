#!/usr/bin/env python3
"""
Maritime Voice Isolation Pipeline

Production-ready maritime voice isolation pipeline that integrates ElevenLabs processing
with the existing RF capture workflow. Provides intelligent batch processing, cost
management, and quality-aware processing specifically optimized for maritime communications.

Author: RF Digital Forensics Toolkit
License: MIT
"""

import json
import logging
import os
import shutil
import sys
import threading
import time
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv

# Import existing modules
try:
    from elevenlabs_voice_isolator import VoiceIsolator

    VOICE_ISOLATOR_AVAILABLE = True
except ImportError:
    VOICE_ISOLATOR_AVAILABLE = False

try:
    sys.path.insert(0, str(Path(__file__).parent / "src"))
    from elevenlabs_rf_processor import process_audio_with_curl

    RF_PROCESSOR_AVAILABLE = True
except ImportError:
    RF_PROCESSOR_AVAILABLE = False


@dataclass
class MaritimeAudioFile:
    """Represents a maritime audio file for processing."""

    path: str
    communication_type: (
        str  # 'coast_guard', 'bridge_to_bridge', 'port_ops', 'marina', 'aviation_atc'
    )
    frequency_band: str  # VHF, UHF, etc.
    priority_level: int  # 1=emergency, 2=high, 3=normal, 4=low
    estimated_duration: float
    source: str  # 'autonomous_hunter', 'batch_file', 'manual'
    metadata: Dict[str, Any]

    @property
    def estimated_cost(self) -> float:
        """Calculate estimated processing cost."""
        return self.estimated_duration * 0.016  # $0.016 per second


@dataclass
class ProcessingSession:
    """Tracks a complete processing session."""

    session_id: str
    start_time: datetime
    end_time: Optional[datetime]
    files_processed: int
    files_successful: int
    total_cost: float
    total_duration_processed: float
    session_config: Dict[str, Any]


@dataclass
class ProcessingResult:
    """Results from processing a single audio file."""

    input_file: str
    output_file: Optional[str]
    success: bool
    processing_time: float
    cost_usd: float
    quality_improvement: Optional[float]
    communication_type: str
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class MaritimeVoiceIsolationPipeline:
    """Production maritime voice isolation pipeline with comprehensive management."""

    def __init__(self, config_file: Optional[str] = None):
        self.project_root = Path(__file__).parent
        self.config = self.load_configuration(config_file)

        # Setup directories
        self.setup_directories()

        # Load environment
        load_dotenv()
        self.api_key = os.getenv("ELEVENLABS_API_KEY")

        # Initialize components
        self.setup_logging()
        self.logger = logging.getLogger(__name__)

        # Processing state
        self.current_session: Optional[ProcessingSession] = None
        self.processing_lock = threading.Lock()
        self.stop_processing = threading.Event()

        # Statistics
        self.session_history: List[ProcessingSession] = []
        self.load_session_history()

    def load_configuration(self, config_file: Optional[str]) -> Dict[str, Any]:
        """Load pipeline configuration."""
        default_config = {
            "processing": {
                "max_concurrent_files": 3,
                "processing_timeout": 300,  # 5 minutes per file
                "retry_failed_files": True,
                "max_retries": 2,
            },
            "cost_control": {
                "daily_budget_usd": 10.0,
                "session_budget_usd": 5.0,
                "emergency_budget_usd": 20.0,
                "cost_per_second": 0.016,
            },
            "quality": {
                "skip_high_quality_threshold": 0.85,
                "minimum_duration_seconds": 2.0,
                "maximum_duration_seconds": 300.0,
                "supported_formats": [".wav", ".mp3", ".flac", ".m4a"],
            },
            "maritime_priorities": {
                "coast_guard": 1,  # Emergency priority
                "emergency": 1,  # Emergency priority
                "bridge_to_bridge": 2,  # High priority
                "port_ops": 3,  # Normal priority
                "marina": 4,  # Low priority
                "aviation_atc": 2,  # High priority (for comparison)
                "unknown": 3,  # Default priority
            },
            "batch_processing": {
                "default_batch_size": 10,
                "priority_batch_size": 25,
                "emergency_batch_size": 50,
            },
        }

        if config_file and Path(config_file).exists():
            try:
                with open(config_file, "r") as f:
                    user_config = json.load(f)
                # Merge configurations
                self._deep_merge_dict(default_config, user_config)
            except Exception as e:
                print(f"Warning: Could not load config file {config_file}: {e}")

        return default_config

    def _deep_merge_dict(self, base: Dict, update: Dict) -> None:
        """Recursively merge dictionaries."""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge_dict(base[key], value)
            else:
                base[key] = value

    def setup_directories(self):
        """Setup required directories."""
        self.base_output_dir = self.project_root / "elevenlabs_isolated"
        self.sessions_dir = self.base_output_dir / "sessions"
        self.logs_dir = self.base_output_dir / "logs"
        self.reports_dir = self.base_output_dir / "reports"
        self.temp_dir = self.base_output_dir / "temp"

        for directory in [
            self.base_output_dir,
            self.sessions_dir,
            self.logs_dir,
            self.reports_dir,
            self.temp_dir,
        ]:
            directory.mkdir(parents=True, exist_ok=True)

    def setup_logging(self):
        """Configure comprehensive logging."""
        log_file = (
            self.logs_dir
            / f"maritime_pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        )

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)],
        )

    def discover_maritime_audio_files(self) -> List[MaritimeAudioFile]:
        """Discover maritime audio files from various sources."""
        self.logger.info("Discovering maritime audio files...")

        discovered_files = []

        # 1. Load from batch files
        discovered_files.extend(self._discover_from_batch_files())

        # 2. Scan RF capture directories
        discovered_files.extend(self._discover_from_rf_captures())

        # 3. Scan for manual maritime audio files
        discovered_files.extend(self._discover_from_manual_files())

        # Sort by priority and estimated quality improvement potential
        discovered_files.sort(key=lambda f: (f.priority_level, -f.estimated_duration))

        self.logger.info(f"Discovered {len(discovered_files)} maritime audio files")
        return discovered_files

    def _discover_from_batch_files(self) -> List[MaritimeAudioFile]:
        """Load files from elevenlabs_batch_*.txt files."""
        batch_files = []

        for batch_file_path in self.project_root.glob("elevenlabs_batch_*.txt"):
            self.logger.info(f"Loading batch file: {batch_file_path.name}")

            try:
                with open(batch_file_path, "r") as f:
                    lines = f.readlines()

                for line_num, line in enumerate(lines, 1):
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue

                    # Parse batch file format: path|type|description or just path
                    parts = line.split("|") if "|" in line else [line]
                    file_path = parts[0].strip()

                    # Skip if file doesn't exist
                    if not Path(file_path).exists():
                        continue

                    # Determine communication type
                    comm_type = self._classify_communication_type(file_path, parts)

                    # Get file duration estimate
                    duration = self._estimate_audio_duration(file_path)

                    # Create MaritimeAudioFile
                    maritime_file = MaritimeAudioFile(
                        path=file_path,
                        communication_type=comm_type,
                        frequency_band=self._determine_frequency_band(comm_type),
                        priority_level=self.config["maritime_priorities"].get(
                            comm_type, 3
                        ),
                        estimated_duration=duration,
                        source=f"batch_file:{batch_file_path.name}",
                        metadata={
                            "batch_file": str(batch_file_path),
                            "line_number": line_num,
                            "description": (
                                parts[2]
                                if len(parts) > 2
                                else f"Maritime sample {line_num}"
                            ),
                        },
                    )
                    batch_files.append(maritime_file)

            except Exception as e:
                self.logger.error(f"Error loading batch file {batch_file_path}: {e}")

        return batch_files

    def _discover_from_rf_captures(self) -> List[MaritimeAudioFile]:
        """Discover files from RF capture directories."""
        rf_files = []

        # Look for autonomous hunter captures
        capture_dirs = list(self.project_root.glob("rf_captures/autonomous_hunt_*"))

        for capture_dir in capture_dirs:
            self.logger.info(f"Scanning RF capture directory: {capture_dir.name}")

            audio_extensions = self.config["quality"]["supported_formats"]
            audio_files = []
            for ext in audio_extensions:
                audio_files.extend(capture_dir.glob(f"*{ext}"))

            for audio_file in audio_files:
                # Classify based on filename and directory
                comm_type = self._classify_rf_capture_type(audio_file)
                duration = self._estimate_audio_duration(str(audio_file))

                # Skip very short files
                if duration < self.config["quality"]["minimum_duration_seconds"]:
                    continue

                maritime_file = MaritimeAudioFile(
                    path=str(audio_file),
                    communication_type=comm_type,
                    frequency_band="Unknown",
                    priority_level=self.config["maritime_priorities"].get(comm_type, 3),
                    estimated_duration=duration,
                    source=f"rf_capture:{capture_dir.name}",
                    metadata={
                        "capture_directory": str(capture_dir),
                        "capture_timestamp": (
                            capture_dir.name.split("_")[-1]
                            if "_" in capture_dir.name
                            else "unknown"
                        ),
                    },
                )
                rf_files.append(maritime_file)

        return rf_files

    def _discover_from_manual_files(self) -> List[MaritimeAudioFile]:
        """Discover manually added maritime files."""
        manual_files = []

        # Look for maritime audio in common directories
        search_dirs = [
            self.project_root / "maritime_audio",
            self.project_root / "test_audio",
            self.project_root / "samples",
        ]

        for search_dir in search_dirs:
            if not search_dir.exists():
                continue

            self.logger.info(f"Scanning manual directory: {search_dir}")

            audio_extensions = self.config["quality"]["supported_formats"]
            for ext in audio_extensions:
                for audio_file in search_dir.rglob(f"*{ext}"):
                    comm_type = self._classify_communication_type(str(audio_file))
                    duration = self._estimate_audio_duration(str(audio_file))

                    maritime_file = MaritimeAudioFile(
                        path=str(audio_file),
                        communication_type=comm_type,
                        frequency_band="Unknown",
                        priority_level=self.config["maritime_priorities"].get(
                            comm_type, 3
                        ),
                        estimated_duration=duration,
                        source="manual",
                        metadata={"source_directory": str(search_dir)},
                    )
                    manual_files.append(maritime_file)

        return manual_files

    def _classify_communication_type(
        self, file_path: str, parts: Optional[List[str]] = None
    ) -> str:
        """Classify the type of maritime communication."""
        file_path_lower = file_path.lower()
        description = parts[1].lower() if parts and len(parts) > 1 else ""
        combined_text = f"{file_path_lower} {description}"

        # Maritime classification patterns
        if any(
            term in combined_text
            for term in ["coast", "guard", "rescue", "emergency", "mayday", "pan"]
        ):
            return "coast_guard"
        elif any(
            term in combined_text for term in ["bridge", "navigation", "vessel", "ship"]
        ):
            return "bridge_to_bridge"
        elif any(
            term in combined_text
            for term in ["port", "harbor", "dock", "terminal", "pilot"]
        ):
            return "port_ops"
        elif any(term in combined_text for term in ["marina", "yacht", "pleasure"]):
            return "marina"
        elif any(
            term in combined_text for term in ["aviation", "atc", "tower", "ground"]
        ):
            return "aviation_atc"
        else:
            return "unknown"

    def _classify_rf_capture_type(self, audio_file: Path) -> str:
        """Classify RF capture based on filename patterns."""
        filename = audio_file.name.lower()

        # Look for frequency indicators in filename
        if any(
            freq in filename for freq in ["156", "157", "158"]
        ):  # VHF maritime frequencies
            return "bridge_to_bridge"
        elif "121.5" in filename or "243.0" in filename:  # Emergency frequencies
            return "coast_guard"
        elif any(
            freq in filename
            for freq in ["118", "119", "120", "121", "122", "123", "124", "125"]
        ):  # Aviation
            return "aviation_atc"
        else:
            return "unknown"

    def _determine_frequency_band(self, comm_type: str) -> str:
        """Determine frequency band based on communication type."""
        freq_map = {
            "coast_guard": "VHF",
            "bridge_to_bridge": "VHF",
            "port_ops": "VHF",
            "marina": "VHF",
            "aviation_atc": "VHF/UHF",
            "unknown": "Unknown",
        }
        return freq_map.get(comm_type, "Unknown")

    def _estimate_audio_duration(self, file_path: str) -> float:
        """Estimate audio file duration."""
        try:
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                return 5.0  # Default estimate

            # Try to get duration from WAV header
            if file_path_obj.suffix.lower() == ".wav":
                try:
                    with wave.open(file_path, "rb") as wav_file:
                        frames = wav_file.getnframes()
                        sample_rate = wav_file.getframerate()
                        return frames / float(sample_rate)
                except:
                    pass

            # Fallback: estimate based on file size (rough approximation)
            file_size = file_path_obj.stat().st_size
            # Assume 16kHz mono 16-bit: ~32KB per second
            estimated_duration = file_size / 32000

            # Clamp to reasonable bounds
            return max(2.0, min(300.0, estimated_duration))

        except Exception:
            return 5.0  # Default fallback

    def check_cost_constraints(
        self, files_to_process: List[MaritimeAudioFile]
    ) -> Tuple[List[MaritimeAudioFile], float]:
        """Check cost constraints and filter files accordingly."""
        self.logger.info("Checking cost constraints...")

        # Calculate total estimated cost
        total_estimated_cost = sum(f.estimated_cost for f in files_to_process)

        # Get available budget
        daily_spent = self._get_daily_spending()
        session_budget = self.config["cost_control"]["session_budget_usd"]
        daily_budget = self.config["cost_control"]["daily_budget_usd"]

        available_daily = max(0, daily_budget - daily_spent)
        available_budget = min(session_budget, available_daily)

        self.logger.info(f"Total estimated cost: ${total_estimated_cost:.3f}")
        self.logger.info(f"Available budget: ${available_budget:.3f}")
        self.logger.info(f"Daily spent so far: ${daily_spent:.3f}")

        if total_estimated_cost <= available_budget:
            return files_to_process, total_estimated_cost

        # Filter files to fit budget, prioritizing by importance
        filtered_files = []
        running_cost = 0.0

        # Sort by priority first (emergency first), then by cost-effectiveness
        sorted_files = sorted(
            files_to_process, key=lambda f: (f.priority_level, f.estimated_cost)
        )

        for file in sorted_files:
            if running_cost + file.estimated_cost <= available_budget:
                filtered_files.append(file)
                running_cost += file.estimated_cost
            else:
                self.logger.info(f"Skipping {file.path} due to budget constraints")

        self.logger.info(
            f"Filtered to {len(filtered_files)} files within budget (${running_cost:.3f})"
        )
        return filtered_files, running_cost

    def _get_daily_spending(self) -> float:
        """Calculate spending for the current day."""
        today = datetime.now().date()
        daily_spending = 0.0

        for session in self.session_history:
            if session.start_time.date() == today:
                daily_spending += session.total_cost

        return daily_spending

    def start_processing_session(
        self, files_to_process: List[MaritimeAudioFile]
    ) -> str:
        """Start a new processing session."""
        session_id = f"maritime_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        self.current_session = ProcessingSession(
            session_id=session_id,
            start_time=datetime.now(),
            end_time=None,
            files_processed=0,
            files_successful=0,
            total_cost=0.0,
            total_duration_processed=0.0,
            session_config=self.config.copy(),
        )

        # Create session directory
        session_dir = self.sessions_dir / session_id
        session_dir.mkdir(parents=True, exist_ok=True)

        # Save session info
        session_info = {
            "session_id": session_id,
            "start_time": self.current_session.start_time.isoformat(),
            "files_to_process": len(files_to_process),
            "estimated_total_cost": sum(f.estimated_cost for f in files_to_process),
            "config": self.config,
        }

        with open(session_dir / "session_info.json", "w") as f:
            json.dump(session_info, f, indent=2, default=str)

        self.logger.info(f"Started processing session: {session_id}")
        self.logger.info(f"Files to process: {len(files_to_process)}")

        return session_id

    def process_maritime_files(
        self, files_to_process: List[MaritimeAudioFile]
    ) -> List[ProcessingResult]:
        """Process maritime files with parallel execution and comprehensive monitoring."""
        if not files_to_process:
            self.logger.warning("No files to process")
            return []

        self.logger.info(
            f"Starting processing of {len(files_to_process)} maritime audio files..."
        )

        session_id = self.start_processing_session(files_to_process)
        session_dir = self.sessions_dir / session_id

        results = []
        successful_count = 0

        # Use ThreadPoolExecutor for parallel processing
        max_workers = min(
            self.config["processing"]["max_concurrent_files"], len(files_to_process)
        )

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all processing tasks
            future_to_file = {
                executor.submit(self._process_single_file, file, session_dir): file
                for file in files_to_process
            }

            # Process completed tasks
            for future in as_completed(future_to_file):
                if self.stop_processing.is_set():
                    self.logger.info("Processing stopped by user request")
                    break

                maritime_file = future_to_file[future]

                try:
                    result = future.result()
                    results.append(result)

                    with self.processing_lock:
                        self.current_session.files_processed += 1
                        self.current_session.total_cost += result.cost_usd
                        self.current_session.total_duration_processed += (
                            maritime_file.estimated_duration
                        )

                        if result.success:
                            successful_count += 1
                            self.current_session.files_successful += 1

                    # Log progress
                    progress = (
                        self.current_session.files_processed
                        / len(files_to_process)
                        * 100
                    )
                    self.logger.info(
                        f"Progress: {self.current_session.files_processed}/{len(files_to_process)} "
                        f"({progress:.1f}%) - Cost: ${self.current_session.total_cost:.3f}"
                    )

                except Exception as e:
                    self.logger.error(f"Error processing {maritime_file.path}: {e}")

                    error_result = ProcessingResult(
                        input_file=maritime_file.path,
                        output_file=None,
                        success=False,
                        processing_time=0.0,
                        cost_usd=0.0,
                        quality_improvement=None,
                        communication_type=maritime_file.communication_type,
                        error_message=str(e),
                    )
                    results.append(error_result)

        # Complete session
        self.complete_processing_session(results)

        self.logger.info(
            f"Processing completed: {successful_count}/{len(files_to_process)} successful"
        )
        self.logger.info(f"Total cost: ${self.current_session.total_cost:.3f}")

        return results

    def _process_single_file(
        self, maritime_file: MaritimeAudioFile, session_dir: Path
    ) -> ProcessingResult:
        """Process a single maritime audio file."""
        start_time = time.time()

        self.logger.info(
            f"Processing: {os.path.basename(maritime_file.path)} "
            f"({maritime_file.communication_type})"
        )

        try:
            # Generate output filename
            input_path = Path(maritime_file.path)
            output_filename = f"{input_path.stem}_isolated{input_path.suffix}"
            output_path = session_dir / output_filename

            # Choose processing method
            if VOICE_ISOLATOR_AVAILABLE:
                success = self._process_with_voice_isolator(
                    maritime_file.path, str(output_path)
                )
            elif RF_PROCESSOR_AVAILABLE:
                success = self._process_with_rf_processor(
                    maritime_file.path, str(output_path)
                )
            else:
                raise Exception("No ElevenLabs processing modules available")

            processing_time = time.time() - start_time

            if success and output_path.exists():
                # Calculate quality improvement (placeholder - would need actual audio analysis)
                quality_improvement = self._estimate_quality_improvement(maritime_file)

                return ProcessingResult(
                    input_file=maritime_file.path,
                    output_file=str(output_path),
                    success=True,
                    processing_time=processing_time,
                    cost_usd=maritime_file.estimated_cost,
                    quality_improvement=quality_improvement,
                    communication_type=maritime_file.communication_type,
                    metadata=maritime_file.metadata,
                )
            else:
                return ProcessingResult(
                    input_file=maritime_file.path,
                    output_file=None,
                    success=False,
                    processing_time=processing_time,
                    cost_usd=0.0,
                    quality_improvement=None,
                    communication_type=maritime_file.communication_type,
                    error_message="Processing failed - no output file generated",
                )

        except Exception as e:
            processing_time = time.time() - start_time
            return ProcessingResult(
                input_file=maritime_file.path,
                output_file=None,
                success=False,
                processing_time=processing_time,
                cost_usd=0.0,
                quality_improvement=None,
                communication_type=maritime_file.communication_type,
                error_message=str(e),
            )

    def _process_with_voice_isolator(self, input_path: str, output_path: str) -> bool:
        """Process using the VoiceIsolator class."""
        try:
            isolator = VoiceIsolator()
            # Assuming the VoiceIsolator has a process method
            if hasattr(isolator, "process_audio_file"):
                return isolator.process_audio_file(input_path, output_path)
            else:
                # Fallback to batch processing method
                batch_results = isolator.process_batch_file([input_path])
                if batch_results and len(batch_results) > 0:
                    # Move result to expected output location
                    result_path = batch_results[0].get("output_file")
                    if result_path and Path(result_path).exists():
                        shutil.move(result_path, output_path)
                        return True
                return False
        except Exception as e:
            self.logger.error(f"VoiceIsolator processing error: {e}")
            return False

    def _process_with_rf_processor(self, input_path: str, output_path: str) -> bool:
        """Process using the RF processor module."""
        try:
            result = process_audio_with_curl(input_path, output_path, self.api_key)
            return result.get("success", False) if result else False
        except Exception as e:
            self.logger.error(f"RF processor error: {e}")
            return False

    def _estimate_quality_improvement(self, maritime_file: MaritimeAudioFile) -> float:
        """Estimate quality improvement (placeholder for actual audio analysis)."""
        # This would be replaced with actual audio quality analysis
        # For now, return estimates based on communication type and source
        improvement_estimates = {
            "coast_guard": 0.7,  # High improvement expected (often noisy emergency conditions)
            "bridge_to_bridge": 0.6,  # Good improvement (ship engine noise)
            "port_ops": 0.5,  # Moderate improvement
            "marina": 0.4,  # Lower improvement (usually cleaner environment)
            "aviation_atc": 0.5,  # Moderate improvement
            "unknown": 0.5,  # Default estimate
        }

        base_improvement = improvement_estimates.get(
            maritime_file.communication_type, 0.5
        )

        # Adjust based on source (autonomous captures likely noisier)
        if maritime_file.source.startswith("rf_capture"):
            base_improvement += 0.1
        elif maritime_file.source.startswith("batch_file"):
            base_improvement -= 0.05

        return min(0.9, max(0.1, base_improvement))

    def complete_processing_session(self, results: List[ProcessingResult]):
        """Complete the current processing session and save results."""
        if not self.current_session:
            return

        self.current_session.end_time = datetime.now()
        session_dir = self.sessions_dir / self.current_session.session_id

        # Save detailed results
        results_data = []
        for result in results:
            result_dict = asdict(result)
            results_data.append(result_dict)

        with open(session_dir / "processing_results.json", "w") as f:
            json.dump(results_data, f, indent=2, default=str)

        # Generate session summary
        session_summary = {
            "session_id": self.current_session.session_id,
            "start_time": self.current_session.start_time.isoformat(),
            "end_time": self.current_session.end_time.isoformat(),
            "duration_minutes": (
                self.current_session.end_time - self.current_session.start_time
            ).total_seconds()
            / 60,
            "files_processed": self.current_session.files_processed,
            "files_successful": self.current_session.files_successful,
            "success_rate": self.current_session.files_successful
            / max(1, self.current_session.files_processed),
            "total_cost_usd": self.current_session.total_cost,
            "total_duration_processed": self.current_session.total_duration_processed,
            "cost_per_second": self.current_session.total_cost
            / max(1, self.current_session.total_duration_processed),
            "communication_type_breakdown": self._generate_type_breakdown(results),
            "quality_improvements": [
                r.quality_improvement
                for r in results
                if r.quality_improvement is not None
            ],
        }

        with open(session_dir / "session_summary.json", "w") as f:
            json.dump(session_summary, f, indent=2, default=str)

        # Add to session history
        self.session_history.append(self.current_session)
        self.save_session_history()

        self.logger.info(f"Session completed: {self.current_session.session_id}")
        self.logger.info(f"Success rate: {session_summary['success_rate']*100:.1f}%")

    def _generate_type_breakdown(
        self, results: List[ProcessingResult]
    ) -> Dict[str, Dict[str, Any]]:
        """Generate breakdown by communication type."""
        breakdown = {}

        for result in results:
            comm_type = result.communication_type
            if comm_type not in breakdown:
                breakdown[comm_type] = {
                    "total": 0,
                    "successful": 0,
                    "total_cost": 0.0,
                    "avg_quality_improvement": 0.0,
                }

            breakdown[comm_type]["total"] += 1
            breakdown[comm_type]["total_cost"] += result.cost_usd

            if result.success:
                breakdown[comm_type]["successful"] += 1

            if result.quality_improvement is not None:
                current_avg = breakdown[comm_type]["avg_quality_improvement"]
                new_count = breakdown[comm_type]["successful"]
                breakdown[comm_type]["avg_quality_improvement"] = (
                    (current_avg * (new_count - 1) + result.quality_improvement)
                    / new_count
                    if new_count > 0
                    else 0
                )

        return breakdown

    def load_session_history(self):
        """Load session history from disk."""
        history_file = self.base_output_dir / "session_history.json"

        if history_file.exists():
            try:
                with open(history_file, "r") as f:
                    history_data = json.load(f)

                self.session_history = []
                for session_data in history_data:
                    session = ProcessingSession(
                        session_id=session_data["session_id"],
                        start_time=datetime.fromisoformat(session_data["start_time"]),
                        end_time=(
                            datetime.fromisoformat(session_data["end_time"])
                            if session_data.get("end_time")
                            else None
                        ),
                        files_processed=session_data["files_processed"],
                        files_successful=session_data["files_successful"],
                        total_cost=session_data["total_cost"],
                        total_duration_processed=session_data[
                            "total_duration_processed"
                        ],
                        session_config=session_data.get("session_config", {}),
                    )
                    self.session_history.append(session)

            except Exception as e:
                self.logger.error(f"Error loading session history: {e}")
                self.session_history = []

    def save_session_history(self):
        """Save session history to disk."""
        history_file = self.base_output_dir / "session_history.json"

        try:
            history_data = []
            for session in self.session_history:
                session_data = {
                    "session_id": session.session_id,
                    "start_time": session.start_time.isoformat(),
                    "end_time": (
                        session.end_time.isoformat() if session.end_time else None
                    ),
                    "files_processed": session.files_processed,
                    "files_successful": session.files_successful,
                    "total_cost": session.total_cost,
                    "total_duration_processed": session.total_duration_processed,
                    "session_config": session.session_config,
                }
                history_data.append(session_data)

            with open(history_file, "w") as f:
                json.dump(history_data, f, indent=2, default=str)

        except Exception as e:
            self.logger.error(f"Error saving session history: {e}")

    def generate_processing_report(self) -> Dict[str, Any]:
        """Generate comprehensive processing report."""
        if not self.session_history:
            return {"error": "No processing sessions found"}

        # Calculate overall statistics
        total_files = sum(s.files_processed for s in self.session_history)
        total_successful = sum(s.files_successful for s in self.session_history)
        total_cost = sum(s.total_cost for s in self.session_history)
        total_duration = sum(s.total_duration_processed for s in self.session_history)

        # Recent activity (last 7 days)
        week_ago = datetime.now() - timedelta(days=7)
        recent_sessions = [s for s in self.session_history if s.start_time >= week_ago]

        report = {
            "generated_at": datetime.now().isoformat(),
            "overall_statistics": {
                "total_sessions": len(self.session_history),
                "total_files_processed": total_files,
                "total_successful": total_successful,
                "overall_success_rate": total_successful / max(1, total_files),
                "total_cost_usd": total_cost,
                "total_audio_duration_hours": total_duration / 3600,
                "average_cost_per_second": total_cost / max(1, total_duration),
            },
            "recent_activity": {
                "sessions_last_7_days": len(recent_sessions),
                "files_processed_last_7_days": sum(
                    s.files_processed for s in recent_sessions
                ),
                "cost_last_7_days": sum(s.total_cost for s in recent_sessions),
            },
            "session_history": [
                {
                    "session_id": s.session_id,
                    "start_time": s.start_time.isoformat(),
                    "files_processed": s.files_processed,
                    "files_successful": s.files_successful,
                    "cost_usd": s.total_cost,
                    "success_rate": s.files_successful / max(1, s.files_processed),
                }
                for s in self.session_history[-10:]  # Last 10 sessions
            ],
        }

        return report

    def run_pipeline(self, budget_override: Optional[float] = None) -> bool:
        """Run the complete maritime voice isolation pipeline."""
        self.logger.info("Starting Maritime Voice Isolation Pipeline...")

        try:
            # Check API credentials
            if not self.api_key:
                self.logger.error(
                    "ElevenLabs API key not configured. Run setup_elevenlabs_credentials.py"
                )
                return False

            # Discover maritime audio files
            maritime_files = self.discover_maritime_audio_files()
            if not maritime_files:
                self.logger.warning("No maritime audio files found for processing")
                return True  # Not an error, just nothing to do

            # Apply cost constraints
            if budget_override:
                self.config["cost_control"]["session_budget_usd"] = budget_override

            filtered_files, estimated_cost = self.check_cost_constraints(maritime_files)

            if not filtered_files:
                self.logger.warning(
                    "No files can be processed within budget constraints"
                )
                return True

            # Process files
            results = self.process_maritime_files(filtered_files)

            # Generate and save report
            report = self.generate_processing_report()
            report_file = (
                self.reports_dir
                / f"pipeline_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )

            with open(report_file, "w") as f:
                json.dump(report, f, indent=2, default=str)

            self.logger.info(
                f"Pipeline completed successfully. Report saved to: {report_file}"
            )

            # Print summary
            successful = len([r for r in results if r.success])
            self.logger.info(
                f"Summary: {successful}/{len(results)} files processed successfully"
            )
            self.logger.info(f"Total cost: ${sum(r.cost_usd for r in results):.3f}")

            return True

        except Exception as e:
            self.logger.error(f"Pipeline execution failed: {e}")
            return False

    def stop_processing_pipeline(self):
        """Stop the processing pipeline gracefully."""
        self.logger.info("Stopping processing pipeline...")
        self.stop_processing.set()


def main():
    """Main pipeline execution."""
    import argparse

    parser = argparse.ArgumentParser(description="Maritime Voice Isolation Pipeline")
    parser.add_argument("--config", help="Configuration file path")
    parser.add_argument("--budget", type=float, help="Session budget override (USD)")
    parser.add_argument(
        "--dry-run", action="store_true", help="Discover files but don't process"
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Generate report from existing sessions",
    )

    args = parser.parse_args()

    try:
        pipeline = MaritimeVoiceIsolationPipeline(config_file=args.config)

        if args.report_only:
            report = pipeline.generate_processing_report()
            print(json.dumps(report, indent=2, default=str))
            return

        if args.dry_run:
            files = pipeline.discover_maritime_audio_files()
            filtered_files, cost = pipeline.check_cost_constraints(files)
            print(f"Found {len(files)} maritime audio files")
            print(f"After cost filtering: {len(filtered_files)} files (${cost:.3f})")
            for file in filtered_files[:10]:  # Show first 10
                print(
                    f"  {file.communication_type}: {os.path.basename(file.path)} (${file.estimated_cost:.3f})"
                )
            return

        success = pipeline.run_pipeline(budget_override=args.budget)
        sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        print("\n⚠️  Pipeline stopped by user")
        if "pipeline" in locals():
            pipeline.stop_processing_pipeline()
        sys.exit(1)
    except Exception as e:
        print(f"❌ Pipeline error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
