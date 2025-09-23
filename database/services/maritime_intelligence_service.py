#!/usr/bin/env python3
from __future__ import annotations

from typing import List, Optional
from dataclasses import dataclass
from datetime import datetime

from ..repositories.maritime_repository import MaritimeRepository
from ..models.maritime_models import (
    MaltaFrequency,
    Vessel,
    VesselPosition,
    EmergencyCall,
    Alert,
    RFSignal,
)


@dataclass
class MaritimeIntelligenceService:
    repo: MaritimeRepository

    @classmethod
    def from_env(cls) -> "MaritimeIntelligenceService":
        return cls(repo=MaritimeRepository.from_env())

    # Frequencies
    def seed_malta_frequencies(self, freqs: List[MaltaFrequency]) -> int:
        return self.repo.upsert_malta_frequencies(freqs)

    # AIS
    def ingest_vessel(self, v: Vessel) -> None:
        self.repo.upsert_vessel(v)

    def ingest_position(self, p: VesselPosition) -> None:
        self.repo.insert_position(p)

    # Emergencies
    def log_emergency(self, e: EmergencyCall) -> str:
        return self.repo.insert_emergency(e)

    # Alerts
    def raise_alert(self, a: Alert) -> str:
        return self.repo.insert_alert(a)

    # RF
    def log_rf_signal(self, s: RFSignal) -> int:
        return self.repo.insert_rf_signal(s)
