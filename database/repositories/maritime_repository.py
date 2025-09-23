#!/usr/bin/env python3
from __future__ import annotations

from typing import List, Optional
from dataclasses import dataclass
from datetime import datetime

from ..config.supabase_config import get_pg_connection
from ..models.maritime_models import (
    MaltaFrequency,
    Vessel,
    VesselPosition,
    EmergencyCall,
    Alert,
    RFSignal,
)


@dataclass
class MaritimeRepository:
    conn: any

    @classmethod
    def from_env(cls) -> "MaritimeRepository":
        return cls(conn=get_pg_connection())

    # Frequencies
    def upsert_malta_frequencies(self, freqs: List[MaltaFrequency]) -> int:
        with self.conn.cursor() as cur:
            count = 0
            for f in freqs:
                cur.execute(
                    """
                    INSERT INTO maritime.malta_frequencies (service, name, frequency_hz, mode, priority, monitored, region, notes)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (service, frequency_hz) DO UPDATE SET
                      name = EXCLUDED.name,
                      mode = EXCLUDED.mode,
                      priority = EXCLUDED.priority,
                      monitored = EXCLUDED.monitored,
                      region = EXCLUDED.region,
                      notes = EXCLUDED.notes
                    """,
                    (
                        f.service,
                        f.name,
                        f.frequency_hz,
                        f.mode,
                        f.priority,
                        f.monitored,
                        f.region,
                        f.notes,
                    ),
                )
                count += 1
            return count

    # AIS
    def upsert_vessel(self, v: Vessel) -> None:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO maritime.vessels (mmsi, name, callsign, vessel_type, flag, length_m, width_m, updated_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s, now())
                ON CONFLICT (mmsi) DO UPDATE SET
                  name = EXCLUDED.name,
                  callsign = EXCLUDED.callsign,
                  vessel_type = EXCLUDED.vessel_type,
                  flag = EXCLUDED.flag,
                  length_m = EXCLUDED.length_m,
                  width_m = EXCLUDED.width_m,
                  updated_at = now()
                """,
                (
                    v.mmsi,
                    v.name,
                    v.callsign,
                    v.vessel_type,
                    v.flag,
                    v.length_m,
                    v.width_m,
                ),
            )

    def insert_position(self, p: VesselPosition) -> None:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO maritime.vessel_positions (mmsi, time_utc, position, sog_kn, cog_deg, heading_deg, nav_status, draught_m, raw_payload)
                VALUES (%s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s, %s, %s, %s, %s, %s)
                """,
                (
                    p.mmsi,
                    p.time_utc,
                    p.lon,
                    p.lat,
                    p.sog_kn,
                    p.cog_deg,
                    p.heading_deg,
                    p.nav_status,
                    p.draught_m,
                    p.raw_payload,
                ),
            )

    # Emergencies
    def insert_emergency(self, e: EmergencyCall) -> str:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO maritime.emergency_calls (time_utc, channel, frequency_hz, severity, caller, location, transcript, audio_raw_url, audio_clean_url, handled_by, status, metadata)
                VALUES (%s,%s,%s,%s,%s, CASE WHEN %s IS NOT NULL AND %s IS NOT NULL THEN ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography ELSE NULL END, %s,%s,%s,%s,%s,%s)
                RETURNING id
                """,
                (
                    e.time_utc,
                    e.channel,
                    e.frequency_hz,
                    e.severity,
                    e.caller,
                    e.lon,
                    e.lat,
                    e.lon,
                    e.lat,
                    e.transcript,
                    e.audio_raw_url,
                    e.audio_clean_url,
                    e.handled_by,
                    e.status,
                    e.metadata,
                ),
            )
            row = cur.fetchone()
            return row["id"] if isinstance(row, dict) else row[0]

    # Alerts
    def insert_alert(self, a: Alert) -> str:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO maritime.alerts (time_utc, severity, category, description, source, frequency_hz, related_mmsi, evidence_ref, metadata)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id
                """,
                (
                    a.time_utc,
                    a.severity,
                    a.category,
                    a.description,
                    a.source,
                    a.frequency_hz,
                    a.related_mmsi,
                    a.evidence_ref,
                    a.metadata,
                ),
            )
            row = cur.fetchone()
            return row["id"] if isinstance(row, dict) else row[0]

    # RF signals
    def insert_rf_signal(self, s: RFSignal) -> int:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO maritime.rf_signals (time_utc, center_hz, bandwidth_hz, sample_rate, location, power_dbfs, features, metadata, iq_url, audio_url)
                VALUES (%s,%s,%s,%s, CASE WHEN %s IS NOT NULL AND %s IS NOT NULL THEN ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography ELSE NULL END, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    s.time_utc,
                    s.center_hz,
                    s.bandwidth_hz,
                    s.sample_rate,
                    s.lon,
                    s.lat,
                    s.lon,
                    s.lat,
                    s.power_dbfs,
                    s.features,
                    s.metadata,
                    s.iq_url,
                    s.audio_url,
                ),
            )
            row = cur.fetchone()
            return row["id"] if isinstance(row, dict) else row[0]
