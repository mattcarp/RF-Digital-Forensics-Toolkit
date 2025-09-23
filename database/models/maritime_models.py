#!/usr/bin/env python3
from __future__ import annotations

from typing import Optional, List
from pydantic import BaseModel, Field


class MaltaFrequency(BaseModel):
    service: str
    name: str
    frequency_hz: int = Field(..., ge=1)
    mode: str
    priority: str = Field(..., pattern=r"^(critical|high|medium|low)$")
    monitored: bool = True
    region: str = "Malta"
    notes: Optional[str] = None


class Vessel(BaseModel):
    mmsi: int = Field(..., ge=100000000, le=999999999)
    name: Optional[str]
    callsign: Optional[str]
    vessel_type: Optional[str]
    flag: Optional[str]
    length_m: Optional[float]
    width_m: Optional[float]


class VesselPosition(BaseModel):
    mmsi: int
    time_utc: str
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    sog_kn: Optional[float]
    cog_deg: Optional[float]
    heading_deg: Optional[float]
    nav_status: Optional[str]
    draught_m: Optional[float]
    raw_payload: Optional[dict]


class EmergencyCall(BaseModel):
    time_utc: str
    channel: str
    frequency_hz: int
    severity: str = Field(..., pattern=r"^(MAYDAY|PAN-PAN|SECURITE|INFO)$")
    caller: Optional[str]
    lat: Optional[float]
    lon: Optional[float]
    transcript: Optional[str]
    audio_raw_url: Optional[str]
    audio_clean_url: Optional[str]
    handled_by: Optional[str]
    status: str = "open"
    metadata: Optional[dict]


class Alert(BaseModel):
    time_utc: str
    severity: str = Field(..., pattern=r"^(critical|high|medium|low)$")
    category: str
    description: str
    source: Optional[str]
    frequency_hz: Optional[int]
    related_mmsi: Optional[int]
    evidence_ref: Optional[str]
    metadata: Optional[dict]


class RFSignal(BaseModel):
    time_utc: str
    center_hz: int
    bandwidth_hz: int
    sample_rate: int
    lat: Optional[float]
    lon: Optional[float]
    power_dbfs: Optional[float]
    features: Optional[List[float]]
    metadata: Optional[dict]
    iq_url: Optional[str]
    audio_url: Optional[str]
