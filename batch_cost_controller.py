#!/usr/bin/env python3
"""
Batch Cost Controller for ElevenLabs Voice Isolation

Advanced batch processing cost controller with comprehensive budget management,
optimization strategies, and intelligent processing decisions for maritime RF audio.

Author: RF Digital Forensics Toolkit
License: MIT
"""

import json
import logging
import os
import sys
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv


class ProcessingStrategy(Enum):
    """Available processing strategies."""

    COST_OPTIMIZED = "cost_optimized"  # Minimize costs, process only high-impact files
    QUALITY_OPTIMIZED = (
        "quality_optimized"  # Maximize quality, ignore cost within budget
    )
    BALANCED = "balanced"  # Balance cost and quality
    EMERGENCY_ONLY = "emergency_only"  # Process only emergency communications
    TIME_OPTIMIZED = "time_optimized"  # Optimize for processing speed


class BudgetType(Enum):
    """Budget time periods."""

    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    SESSION = "session"


@dataclass
class BudgetConfig:
    """Budget configuration for different time periods."""

    hourly_budget: float = 2.0
    daily_budget: float = 10.0
    weekly_budget: float = 50.0
    monthly_budget: float = 150.0
    session_budget: float = 5.0
    emergency_budget: float = 20.0  # Special budget for emergency communications


@dataclass
class ProcessingDecision:
    """Decision about whether to process a file."""

    should_process: bool
    reason: str
    priority_score: float
    estimated_cost: float
    estimated_quality_improvement: float
    processing_order: int


@dataclass
class CostRecord:
    """Record of processing costs."""

    timestamp: datetime
    file_path: str
    communication_type: str
    actual_cost: float
    estimated_cost: float
    processing_time: float
    quality_improvement: Optional[float]
    session_id: str


@dataclass
class BudgetAlert:
    """Budget alert information."""

    alert_type: str  # 'warning', 'critical', 'exceeded'
    budget_type: BudgetType
    current_spending: float
    budget_limit: float
    percentage_used: float
    message: str
    timestamp: datetime


class BatchCostController:
    """Advanced cost controller for ElevenLabs batch processing."""

    def __init__(self, config_file: Optional[str] = None):
        self.project_root = Path(__file__).parent
        self.data_dir = self.project_root / "cost_control_data"
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Load configuration
        self.config = self.load_config(config_file)
        self.budget_config = BudgetConfig(**self.config.get("budgets", {}))

        # Load environment
        load_dotenv()

        # Setup logging
        self.setup_logging()
        self.logger = logging.getLogger(__name__)

        # Cost tracking
        self.cost_records: List[CostRecord] = []
        self.active_alerts: List[BudgetAlert] = []
        self.processing_lock = threading.Lock()

        # Load historical data
        self.load_cost_history()

        # Pricing information (per second of audio)
        self.current_pricing = {
            "base_rate": 0.016,  # $0.016 per second as documented
            "last_updated": datetime.now(),
            "currency": "USD",
        }

    def load_config(self, config_file: Optional[str]) -> Dict[str, Any]:
        """Load cost controller configuration."""
        default_config = {
            "budgets": {
                "hourly_budget": 2.0,
                "daily_budget": 10.0,
                "weekly_budget": 50.0,
                "monthly_budget": 150.0,
                "session_budget": 5.0,
                "emergency_budget": 20.0,
            },
            "quality_thresholds": {
                "skip_high_quality": 0.85,  # Skip files already this good
                "minimum_improvement": 0.15,  # Minimum expected improvement to process
                "emergency_override": 0.05,  # Process emergency even if low improvement
            },
            "cost_optimization": {
                "batch_size_min": 5,
                "batch_size_max": 50,
                "batch_size_emergency": 100,
                "cost_efficiency_threshold": 0.02,  # $/second minimum efficiency
                "priority_cost_multiplier": 1.5,  # Allow higher costs for high priority
            },
            "alerts": {
                "warning_threshold": 0.75,  # Alert at 75% of budget
                "critical_threshold": 0.90,  # Critical alert at 90%
                "auto_pause_threshold": 0.95,  # Auto-pause at 95%
            },
            "processing_strategies": {
                "cost_optimized": {
                    "max_cost_per_file": 0.30,
                    "quality_threshold": 0.60,
                    "priority_boost": 1.2,
                },
                "quality_optimized": {
                    "max_cost_per_file": 2.00,
                    "quality_threshold": 0.30,
                    "priority_boost": 2.0,
                },
                "balanced": {
                    "max_cost_per_file": 0.80,
                    "quality_threshold": 0.45,
                    "priority_boost": 1.5,
                },
                "emergency_only": {
                    "max_cost_per_file": 5.00,
                    "quality_threshold": 0.10,
                    "priority_boost": 10.0,
                },
            },
        }

        if config_file and Path(config_file).exists():
            try:
                with open(config_file, "r") as f:
                    user_config = json.load(f)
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

    def setup_logging(self):
        """Setup logging for cost control."""
        log_file = (
            self.data_dir / f"cost_control_{datetime.now().strftime('%Y%m%d')}.log"
        )

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[logging.FileHandler(log_file), logging.StreamHandler(sys.stdout)],
        )

    def load_cost_history(self):
        """Load historical cost records."""
        history_file = self.data_dir / "cost_history.json"

        if history_file.exists():
            try:
                with open(history_file, "r") as f:
                    history_data = json.load(f)

                self.cost_records = []
                for record_data in history_data:
                    record = CostRecord(
                        timestamp=datetime.fromisoformat(record_data["timestamp"]),
                        file_path=record_data["file_path"],
                        communication_type=record_data["communication_type"],
                        actual_cost=record_data["actual_cost"],
                        estimated_cost=record_data["estimated_cost"],
                        processing_time=record_data["processing_time"],
                        quality_improvement=record_data.get("quality_improvement"),
                        session_id=record_data["session_id"],
                    )
                    self.cost_records.append(record)

                self.logger.info(
                    f"Loaded {len(self.cost_records)} historical cost records"
                )

            except Exception as e:
                self.logger.error(f"Error loading cost history: {e}")
                self.cost_records = []

    def save_cost_history(self):
        """Save cost records to disk."""
        history_file = self.data_dir / "cost_history.json"

        try:
            history_data = []
            for record in self.cost_records:
                record_data = {
                    "timestamp": record.timestamp.isoformat(),
                    "file_path": record.file_path,
                    "communication_type": record.communication_type,
                    "actual_cost": record.actual_cost,
                    "estimated_cost": record.estimated_cost,
                    "processing_time": record.processing_time,
                    "quality_improvement": record.quality_improvement,
                    "session_id": record.session_id,
                }
                history_data.append(record_data)

            with open(history_file, "w") as f:
                json.dump(history_data, f, indent=2, default=str)

        except Exception as e:
            self.logger.error(f"Error saving cost history: {e}")

    def get_spending_for_period(self, budget_type: BudgetType) -> float:
        """Get spending for a specific time period."""
        now = datetime.now()

        if budget_type == BudgetType.HOURLY:
            cutoff = now - timedelta(hours=1)
        elif budget_type == BudgetType.DAILY:
            cutoff = now - timedelta(days=1)
        elif budget_type == BudgetType.WEEKLY:
            cutoff = now - timedelta(weeks=1)
        elif budget_type == BudgetType.MONTHLY:
            cutoff = now - timedelta(days=30)
        else:  # SESSION
            # For session budget, we only care about current session
            return 0.0

        return sum(
            record.actual_cost
            for record in self.cost_records
            if record.timestamp >= cutoff
        )

    def get_budget_status(self) -> Dict[str, Dict[str, float]]:
        """Get current budget status for all time periods."""
        status = {}

        for budget_type in BudgetType:
            if budget_type == BudgetType.SESSION:
                continue  # Session budget handled separately

            spending = self.get_spending_for_period(budget_type)
            budget_attr = f"{budget_type.value}_budget"
            budget_limit = getattr(self.budget_config, budget_attr)

            status[budget_type.value] = {
                "spending": spending,
                "budget": budget_limit,
                "remaining": max(0, budget_limit - spending),
                "percentage_used": (
                    (spending / budget_limit) * 100 if budget_limit > 0 else 0
                ),
            }

        return status

    def check_budget_alerts(self) -> List[BudgetAlert]:
        """Check for budget alerts and generate new ones."""
        new_alerts = []
        budget_status = self.get_budget_status()

        for period, status in budget_status.items():
            percentage = status["percentage_used"]
            spending = status["spending"]
            budget = status["budget"]

            budget_type = BudgetType(period)

            # Check alert thresholds
            if percentage >= self.config["alerts"]["critical_threshold"] * 100:
                alert = BudgetAlert(
                    alert_type="critical",
                    budget_type=budget_type,
                    current_spending=spending,
                    budget_limit=budget,
                    percentage_used=percentage,
                    message=f"CRITICAL: {percentage:.1f}% of {period} budget used (${spending:.2f}/${budget:.2f})",
                    timestamp=datetime.now(),
                )
                new_alerts.append(alert)

            elif percentage >= self.config["alerts"]["warning_threshold"] * 100:
                alert = BudgetAlert(
                    alert_type="warning",
                    budget_type=budget_type,
                    current_spending=spending,
                    budget_limit=budget,
                    percentage_used=percentage,
                    message=f"WARNING: {percentage:.1f}% of {period} budget used (${spending:.2f}/${budget:.2f})",
                    timestamp=datetime.now(),
                )
                new_alerts.append(alert)

        # Update active alerts (remove old ones, add new ones)
        self.active_alerts = [
            alert
            for alert in self.active_alerts
            if alert.timestamp > datetime.now() - timedelta(hours=1)
        ]
        self.active_alerts.extend(new_alerts)

        return new_alerts

    def estimate_file_processing_cost(
        self, file_path: str, duration_seconds: float
    ) -> float:
        """Estimate cost for processing a single file."""
        base_cost = duration_seconds * self.current_pricing["base_rate"]

        # Add small overhead for API calls
        overhead = 0.001  # $0.001 overhead per file

        return base_cost + overhead

    def analyze_file_quality(self, file_path: str, communication_type: str) -> float:
        """Analyze file quality to estimate improvement potential."""
        # This is a placeholder for actual audio quality analysis
        # In a real implementation, this would analyze the audio file

        # Estimate quality improvement based on communication type and historical data
        improvement_estimates = {
            "coast_guard": 0.70,  # High improvement potential (emergency conditions)
            "emergency": 0.75,  # Very high improvement potential
            "bridge_to_bridge": 0.60,  # Good improvement (engine noise)
            "port_ops": 0.50,  # Moderate improvement
            "marina": 0.40,  # Lower improvement (cleaner environment)
            "aviation_atc": 0.55,  # Moderate to good improvement
            "unknown": 0.45,  # Conservative estimate
        }

        base_improvement = improvement_estimates.get(communication_type, 0.45)

        # Adjust based on file characteristics (placeholder logic)
        file_path_lower = file_path.lower()

        # Autonomous captures tend to be noisier
        if "autonomous" in file_path_lower or "rf_capture" in file_path_lower:
            base_improvement += 0.10

        # Batch files might be pre-selected for quality
        if "batch" in file_path_lower:
            base_improvement -= 0.05

        # Emergency communications get higher improvement estimates
        if any(term in file_path_lower for term in ["emergency", "mayday", "distress"]):
            base_improvement = max(base_improvement, 0.70)

        return min(0.90, max(0.10, base_improvement))

    def calculate_processing_priority(
        self,
        file_path: str,
        communication_type: str,
        estimated_cost: float,
        quality_improvement: float,
        strategy: ProcessingStrategy,
    ) -> float:
        """Calculate processing priority score for a file."""
        # Base priority based on communication type
        priority_map = {
            "coast_guard": 100,
            "emergency": 100,
            "bridge_to_bridge": 80,
            "aviation_atc": 75,
            "port_ops": 60,
            "marina": 40,
            "unknown": 50,
        }

        base_priority = priority_map.get(communication_type, 50)

        # Adjust based on strategy
        strategy_config = self.config["processing_strategies"][strategy.value]
        priority_boost = strategy_config["priority_boost"]

        # Quality improvement factor
        quality_factor = quality_improvement

        # Cost efficiency factor (higher is better)
        cost_efficiency = quality_improvement / max(0.01, estimated_cost)

        # Emergency override
        emergency_terms = ["emergency", "mayday", "distress", "pan"]
        is_emergency = communication_type in ["coast_guard", "emergency"] or any(
            term in file_path.lower() for term in emergency_terms
        )

        if is_emergency:
            base_priority *= 2.0

        # Calculate final priority
        priority_score = (
            base_priority * priority_boost * quality_factor * cost_efficiency
        )

        return min(1000.0, max(0.0, priority_score))

    def make_processing_decisions(
        self,
        files_info: List[Dict[str, Any]],
        strategy: ProcessingStrategy,
        session_budget: Optional[float] = None,
    ) -> List[ProcessingDecision]:
        """Make processing decisions for a batch of files."""
        self.logger.info(
            f"Making processing decisions for {len(files_info)} files using {strategy.value} strategy"
        )

        if session_budget is None:
            session_budget = self.budget_config.session_budget

        decisions = []
        strategy_config = self.config["processing_strategies"][strategy.value]

        # Calculate metrics for each file
        for file_info in files_info:
            file_path = file_info["path"]
            communication_type = file_info.get("communication_type", "unknown")
            duration = file_info.get("duration", 10.0)  # Default 10 seconds if unknown

            # Estimate costs and quality
            estimated_cost = self.estimate_file_processing_cost(file_path, duration)
            quality_improvement = self.analyze_file_quality(
                file_path, communication_type
            )

            # Calculate priority
            priority_score = self.calculate_processing_priority(
                file_path,
                communication_type,
                estimated_cost,
                quality_improvement,
                strategy,
            )

            # Determine if file should be processed
            should_process = True
            reason = "Approved for processing"

            # Check strategy-specific constraints
            max_cost = strategy_config["max_cost_per_file"]
            quality_threshold = strategy_config["quality_threshold"]

            if estimated_cost > max_cost:
                should_process = False
                reason = f"Cost too high: ${estimated_cost:.3f} > ${max_cost:.3f}"

            elif quality_improvement < quality_threshold:
                # Check for emergency override
                emergency_terms = ["emergency", "mayday", "distress", "pan"]
                is_emergency = communication_type in [
                    "coast_guard",
                    "emergency",
                ] or any(term in file_path.lower() for term in emergency_terms)

                if not is_emergency:
                    should_process = False
                    reason = f"Quality improvement too low: {quality_improvement:.2f} < {quality_threshold:.2f}"
                else:
                    reason = (
                        "Emergency override: processing despite low quality improvement"
                    )

            decision = ProcessingDecision(
                should_process=should_process,
                reason=reason,
                priority_score=priority_score,
                estimated_cost=estimated_cost,
                estimated_quality_improvement=quality_improvement,
                processing_order=0,  # Will be set after sorting
            )
            decisions.append(decision)

        # Sort approved decisions by priority
        approved_decisions = [d for d in decisions if d.should_process]
        approved_decisions.sort(key=lambda d: d.priority_score, reverse=True)

        # Apply budget constraints
        final_decisions = self.apply_budget_constraints(
            approved_decisions, session_budget
        )

        # Set processing order
        for i, decision in enumerate(final_decisions):
            decision.processing_order = i + 1

        # Combine approved and rejected decisions
        rejected_decisions = [d for d in decisions if not d.should_process]
        all_decisions = final_decisions + rejected_decisions

        self.logger.info(
            f"Processing decisions: {len(final_decisions)} approved, {len(rejected_decisions)} rejected"
        )

        return all_decisions

    def apply_budget_constraints(
        self, decisions: List[ProcessingDecision], session_budget: float
    ) -> List[ProcessingDecision]:
        """Apply budget constraints to processing decisions."""
        # Check current budget status
        alerts = self.check_budget_alerts()

        # Check if we should auto-pause due to budget
        for alert in alerts:
            if alert.alert_type == "critical" and alert.percentage_used >= 95:
                self.logger.warning(
                    f"Auto-pausing due to budget constraint: {alert.message}"
                )
                return []  # Return no approved decisions

        # Calculate available budget considering all time periods
        budget_status = self.get_budget_status()
        available_budgets = []

        for period, status in budget_status.items():
            if status["remaining"] > 0:
                available_budgets.append(status["remaining"])

        # Use the most restrictive budget (minimum available)
        if available_budgets:
            max_available = min(min(available_budgets), session_budget)
        else:
            max_available = session_budget

        # Select decisions that fit within budget
        approved_decisions = []
        running_cost = 0.0

        for decision in decisions:
            if running_cost + decision.estimated_cost <= max_available:
                approved_decisions.append(decision)
                running_cost += decision.estimated_cost
            else:
                decision.should_process = False
                decision.reason = f"Budget constraint: would exceed available budget (${max_available:.3f})"

        self.logger.info(
            f"Budget filtering: ${running_cost:.3f} total cost within ${max_available:.3f} budget"
        )

        return approved_decisions

    def optimize_batch_processing(
        self,
        decisions: List[ProcessingDecision],
        target_batch_size: Optional[int] = None,
    ) -> List[List[ProcessingDecision]]:
        """Optimize batch processing by grouping decisions efficiently."""
        if target_batch_size is None:
            target_batch_size = self.config["cost_optimization"]["batch_size_min"]

        approved_decisions = [d for d in decisions if d.should_process]

        if not approved_decisions:
            return []

        # Sort by priority
        approved_decisions.sort(key=lambda d: d.priority_score, reverse=True)

        # Group into batches
        batches = []
        current_batch = []
        current_batch_cost = 0.0

        max_batch_size = self.config["cost_optimization"]["batch_size_max"]
        max_batch_cost = (
            self.budget_config.session_budget * 0.3
        )  # 30% of session budget per batch

        for decision in approved_decisions:
            # Check if adding this decision would exceed batch limits
            if (
                len(current_batch) >= max_batch_size
                or current_batch_cost + decision.estimated_cost > max_batch_cost
            ):

                if current_batch:
                    batches.append(current_batch)
                    current_batch = []
                    current_batch_cost = 0.0

            current_batch.append(decision)
            current_batch_cost += decision.estimated_cost

            # Start new batch if target size reached
            if len(current_batch) >= target_batch_size:
                batches.append(current_batch)
                current_batch = []
                current_batch_cost = 0.0

        # Add remaining decisions to final batch
        if current_batch:
            batches.append(current_batch)

        self.logger.info(f"Created {len(batches)} optimized batches for processing")

        return batches

    def record_processing_cost(
        self,
        file_path: str,
        communication_type: str,
        estimated_cost: float,
        actual_cost: float,
        processing_time: float,
        quality_improvement: Optional[float],
        session_id: str,
    ):
        """Record actual processing cost for tracking and optimization."""
        with self.processing_lock:
            record = CostRecord(
                timestamp=datetime.now(),
                file_path=file_path,
                communication_type=communication_type,
                actual_cost=actual_cost,
                estimated_cost=estimated_cost,
                processing_time=processing_time,
                quality_improvement=quality_improvement,
                session_id=session_id,
            )

            self.cost_records.append(record)
            self.save_cost_history()

            # Check for new budget alerts after recording cost
            new_alerts = self.check_budget_alerts()
            for alert in new_alerts:
                self.logger.warning(alert.message)

            self.logger.info(
                f"Recorded cost: ${actual_cost:.3f} for {os.path.basename(file_path)} "
                f"({communication_type})"
            )

    def generate_cost_efficiency_report(self) -> Dict[str, Any]:
        """Generate comprehensive cost efficiency report."""
        if not self.cost_records:
            return {"error": "No cost records available"}

        # Overall statistics
        total_records = len(self.cost_records)
        total_actual_cost = sum(r.actual_cost for r in self.cost_records)
        total_estimated_cost = sum(r.estimated_cost for r in self.cost_records)
        total_processing_time = sum(r.processing_time for r in self.cost_records)

        # Cost estimation accuracy
        cost_estimation_errors = [
            abs(r.actual_cost - r.estimated_cost) / max(0.001, r.estimated_cost)
            for r in self.cost_records
        ]
        avg_estimation_error = sum(cost_estimation_errors) / len(cost_estimation_errors)

        # Communication type breakdown
        type_breakdown = {}
        for record in self.cost_records:
            comm_type = record.communication_type
            if comm_type not in type_breakdown:
                type_breakdown[comm_type] = {
                    "count": 0,
                    "total_cost": 0.0,
                    "avg_cost": 0.0,
                    "avg_quality_improvement": 0.0,
                    "quality_count": 0,
                }

            stats = type_breakdown[comm_type]
            stats["count"] += 1
            stats["total_cost"] += record.actual_cost

            if record.quality_improvement is not None:
                stats["avg_quality_improvement"] = (
                    stats["avg_quality_improvement"] * stats["quality_count"]
                    + record.quality_improvement
                ) / (stats["quality_count"] + 1)
                stats["quality_count"] += 1

        # Calculate averages
        for stats in type_breakdown.values():
            stats["avg_cost"] = stats["total_cost"] / max(1, stats["count"])

        # Budget status
        budget_status = self.get_budget_status()

        # Cost trends (last 7 days)
        week_ago = datetime.now() - timedelta(days=7)
        recent_records = [r for r in self.cost_records if r.timestamp >= week_ago]
        daily_costs = {}

        for record in recent_records:
            day = record.timestamp.date().isoformat()
            daily_costs[day] = daily_costs.get(day, 0.0) + record.actual_cost

        report = {
            "generated_at": datetime.now().isoformat(),
            "overall_statistics": {
                "total_files_processed": total_records,
                "total_actual_cost": total_actual_cost,
                "total_estimated_cost": total_estimated_cost,
                "cost_estimation_accuracy": 1.0 - avg_estimation_error,
                "average_cost_per_file": total_actual_cost / max(1, total_records),
                "total_processing_time_hours": total_processing_time / 3600,
                "cost_per_hour": total_actual_cost
                / max(0.1, total_processing_time / 3600),
            },
            "communication_type_breakdown": type_breakdown,
            "budget_status": budget_status,
            "active_alerts": [
                {
                    "type": alert.alert_type,
                    "budget_period": alert.budget_type.value,
                    "message": alert.message,
                    "percentage_used": alert.percentage_used,
                    "timestamp": alert.timestamp.isoformat(),
                }
                for alert in self.active_alerts
            ],
            "daily_cost_trend": daily_costs,
            "recommendations": self._generate_cost_recommendations(
                type_breakdown, budget_status
            ),
        }

        return report

    def _generate_cost_recommendations(
        self, type_breakdown: Dict, budget_status: Dict
    ) -> List[str]:
        """Generate cost optimization recommendations."""
        recommendations = []

        # Check for expensive communication types
        if type_breakdown:
            most_expensive = max(type_breakdown.items(), key=lambda x: x[1]["avg_cost"])
            if most_expensive[1]["avg_cost"] > 1.0:
                recommendations.append(
                    f"Consider reviewing {most_expensive[0]} processing - "
                    f"average cost is ${most_expensive[1]['avg_cost']:.2f} per file"
                )

        # Check budget usage patterns
        for period, status in budget_status.items():
            if status["percentage_used"] > 80:
                recommendations.append(
                    f"High {period} budget usage ({status['percentage_used']:.1f}%) - "
                    f"consider reducing batch sizes or using cost-optimized strategy"
                )

        # Quality vs cost recommendations
        if type_breakdown:
            low_roi_types = [
                comm_type
                for comm_type, stats in type_breakdown.items()
                if stats["avg_quality_improvement"] < 0.3 and stats["avg_cost"] > 0.5
            ]

            if low_roi_types:
                recommendations.append(
                    f"Consider skipping these low-ROI communication types: {', '.join(low_roi_types)}"
                )

        if not recommendations:
            recommendations.append(
                "Cost management is optimal - continue current strategy"
            )

        return recommendations

    def export_cost_data(
        self, output_file: str, date_range: Optional[Tuple[datetime, datetime]] = None
    ):
        """Export cost data for external analysis."""
        records_to_export = self.cost_records

        if date_range:
            start_date, end_date = date_range
            records_to_export = [
                r for r in self.cost_records if start_date <= r.timestamp <= end_date
            ]

        export_data = []
        for record in records_to_export:
            export_data.append(
                {
                    "timestamp": record.timestamp.isoformat(),
                    "file_path": record.file_path,
                    "communication_type": record.communication_type,
                    "actual_cost": record.actual_cost,
                    "estimated_cost": record.estimated_cost,
                    "processing_time": record.processing_time,
                    "quality_improvement": record.quality_improvement,
                    "session_id": record.session_id,
                }
            )

        with open(output_file, "w") as f:
            json.dump(export_data, f, indent=2, default=str)

        self.logger.info(f"Exported {len(export_data)} cost records to {output_file}")


def main():
    """Main cost controller functionality."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Batch Cost Controller for ElevenLabs Processing"
    )
    parser.add_argument("--config", help="Configuration file path")
    parser.add_argument(
        "--strategy",
        choices=[s.value for s in ProcessingStrategy],
        default="balanced",
        help="Processing strategy",
    )
    parser.add_argument("--budget", type=float, help="Session budget override")
    parser.add_argument(
        "--report", action="store_true", help="Generate cost efficiency report"
    )
    parser.add_argument("--export", help="Export cost data to JSON file")

    args = parser.parse_args()

    try:
        controller = BatchCostController(config_file=args.config)

        if args.report:
            report = controller.generate_cost_efficiency_report()
            print(json.dumps(report, indent=2, default=str))
            return

        if args.export:
            controller.export_cost_data(args.export)
            print(f"Cost data exported to {args.export}")
            return

        # Example usage: analyze batch files for processing decisions
        batch_files = list(Path.cwd().glob("elevenlabs_batch_*.txt"))
        if not batch_files:
            print("No batch files found for analysis")
            return

        # Load files from first batch file
        files_info = []
        with open(batch_files[0], "r") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if line and not line.startswith("#"):
                    files_info.append(
                        {
                            "path": line.split("|")[0] if "|" in line else line,
                            "communication_type": "maritime",  # Simplified
                            "duration": 10.0,  # Default estimate
                        }
                    )

        # Make processing decisions
        strategy = ProcessingStrategy(args.strategy)
        decisions = controller.make_processing_decisions(
            files_info, strategy, args.budget
        )

        # Display results
        approved = [d for d in decisions if d.should_process]
        rejected = [d for d in decisions if not d.should_process]

        print(f"\nProcessing Analysis ({strategy.value} strategy):")
        print(f"Files analyzed: {len(decisions)}")
        print(f"Approved for processing: {len(approved)}")
        print(f"Rejected: {len(rejected)}")

        if approved:
            total_cost = sum(d.estimated_cost for d in approved)
            print(f"Estimated total cost: ${total_cost:.3f}")

            print("\nTop 5 approved files:")
            for i, decision in enumerate(approved[:5], 1):
                file_name = os.path.basename(
                    files_info[decisions.index(decision)]["path"]
                )
                print(
                    f"  {i}. {file_name} - ${decision.estimated_cost:.3f} "
                    f"(priority: {decision.priority_score:.1f})"
                )

    except Exception as e:
        print(f"❌ Cost controller error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
