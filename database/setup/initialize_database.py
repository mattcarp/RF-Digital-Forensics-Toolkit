#!/usr/bin/env python3
from __future__ import annotations

import os
from pathlib import Path
from datetime import datetime

from database.config.supabase_config import get_pg_connection
from database.models.maritime_models import MaltaFrequency
from database.services.maritime_intelligence_service import MaritimeIntelligenceService

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_SQL = ROOT / "database" / "schema" / "maritime_forensics.sql"


def run_schema_sql(conn) -> None:
    sql = SCHEMA_SQL.read_text()
    with conn.cursor() as cur:
        cur.execute(sql)


def seed_malta_frequencies(service: MaritimeIntelligenceService) -> int:
    freqs = [
        MaltaFrequency(service="maritime", name="Channel 16", frequency_hz=156_800_000, mode="NFM", priority="critical"),
        MaltaFrequency(service="maritime", name="Channel 70 (DSC)", frequency_hz=156_525_000, mode="DSC", priority="high"),
        MaltaFrequency(service="maritime", name="AIS A", frequency_hz=161_975_000, mode="GMSK", priority="high"),
        MaltaFrequency(service="maritime", name="AIS B", frequency_hz=162_025_000, mode="GMSK", priority="high"),
        MaltaFrequency(service="aviation", name="Guard", frequency_hz=121_500_000, mode="AM", priority="critical"),
    ]
    return service.seed_malta_frequencies(freqs)


def main() -> None:
    conn = get_pg_connection()
    run_schema_sql(conn)

    service = MaritimeIntelligenceService.from_env()
    inserted = seed_malta_frequencies(service)
    print(f"Seeded/updated {inserted} Malta frequencies")


if __name__ == "__main__":
    main()
