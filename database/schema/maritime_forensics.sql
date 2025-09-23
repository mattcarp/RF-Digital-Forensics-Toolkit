-- Maritime Forensics Schema (Supabase / PostgreSQL)
-- Date: 2025-09-17
-- Purpose: AIS tracking, emergency logging, Malta frequency allocations, alerts, and signal data

-- Extensions
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS vector; -- pgvector
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Namespaces
CREATE SCHEMA IF NOT EXISTS maritime;

-- Audit & chain of custody
CREATE TABLE IF NOT EXISTS maritime.chain_of_custody (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  evidence_type text NOT NULL,
  evidence_ref  text NOT NULL,
  action        text NOT NULL, -- collected, transferred, analyzed, archived
  actor         text NOT NULL,
  notes         text,
  at            timestamptz NOT NULL DEFAULT now()
);

-- Malta frequency allocations
CREATE TABLE IF NOT EXISTS maritime.malta_frequencies (
  id            bigserial PRIMARY KEY,
  service       text NOT NULL,       -- maritime, aviation, broadcast, coastguard
  name          text NOT NULL,       -- e.g. Channel 16
  frequency_hz  bigint NOT NULL,
  mode          text NOT NULL,       -- NFM, AM, WFM, DSC, GMSK
  priority      text NOT NULL CHECK (priority IN ('critical','high','medium','low')),
  monitored     boolean NOT NULL DEFAULT true,
  region        text DEFAULT 'Malta',
  notes         text
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_malta_freq_unique
  ON maritime.malta_frequencies (service, frequency_hz);

-- AIS vessels metadata
CREATE TABLE IF NOT EXISTS maritime.vessels (
  mmsi          bigint PRIMARY KEY,
  name          text,
  callsign      text,
  vessel_type   text,
  flag          text,
  length_m      numeric(6,2),
  width_m       numeric(6,2),
  updated_at    timestamptz NOT NULL DEFAULT now()
);

-- AIS positions (time-series)
CREATE TABLE IF NOT EXISTS maritime.vessel_positions (
  id            bigserial PRIMARY KEY,
  mmsi          bigint NOT NULL REFERENCES maritime.vessels(mmsi) ON DELETE CASCADE,
  time_utc      timestamptz NOT NULL,
  position      geography(Point, 4326) NOT NULL,
  sog_kn        numeric(6,2), -- speed over ground
  cog_deg       numeric(6,2), -- course over ground
  heading_deg   numeric(6,2),
  nav_status    text,
  draught_m     numeric(5,2),
  raw_payload   jsonb,
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_vessel_positions_mmsi_time
  ON maritime.vessel_positions (mmsi, time_utc DESC);
CREATE INDEX IF NOT EXISTS idx_vessel_positions_geom
  ON maritime.vessel_positions USING GIST (position);

-- Emergency calls
CREATE TABLE IF NOT EXISTS maritime.emergency_calls (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  time_utc      timestamptz NOT NULL DEFAULT now(),
  channel       text NOT NULL,              -- e.g. CH16
  frequency_hz  bigint NOT NULL,
  severity      text NOT NULL CHECK (severity IN ('MAYDAY','PAN-PAN','SECURITE','INFO')),
  caller        text,
  location      geography(Point, 4326),
  transcript    text,
  audio_raw_url text,
  audio_clean_url text,
  handled_by    text,                       -- agency/role
  status        text NOT NULL DEFAULT 'open',  -- open, ack, closed
  metadata      jsonb
);

CREATE INDEX IF NOT EXISTS idx_emergency_calls_time
  ON maritime.emergency_calls (time_utc DESC);

-- Alerts & incidents
CREATE TABLE IF NOT EXISTS maritime.alerts (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  time_utc      timestamptz NOT NULL DEFAULT now(),
  severity      text NOT NULL CHECK (severity IN ('critical','high','medium','low')),
  category      text NOT NULL,      -- distress, dsc, interference, anomaly
  description   text NOT NULL,
  source        text,               -- system/component
  frequency_hz  bigint,
  related_mmsi  bigint,
  evidence_ref  text,
  metadata      jsonb
);

CREATE INDEX IF NOT EXISTS idx_alerts_time
  ON maritime.alerts (time_utc DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_mmsi
  ON maritime.alerts (related_mmsi);

-- RF signal captures (time-series + vectors)
CREATE TABLE IF NOT EXISTS maritime.rf_signals (
  id            bigserial PRIMARY KEY,
  time_utc      timestamptz NOT NULL DEFAULT now(),
  center_hz     bigint NOT NULL,
  bandwidth_hz  integer NOT NULL,
  sample_rate   integer NOT NULL,
  location      geography(Point, 4326),
  power_dbfs    numeric(6,2),
  features      vector(128),            -- pgvector embedding
  metadata      jsonb,
  iq_url        text,
  audio_url     text
);

CREATE INDEX IF NOT EXISTS idx_rf_signals_time
  ON maritime.rf_signals (time_utc DESC);
CREATE INDEX IF NOT EXISTS idx_rf_signals_vector
  ON maritime.rf_signals USING ivfflat (features vector_cosine);

-- RLS (example policies for Supabase; adjust as needed)
ALTER TABLE maritime.emergency_calls ENABLE ROW LEVEL SECURITY;
CREATE POLICY emergency_read_all ON maritime.emergency_calls FOR SELECT USING (true);
CREATE POLICY emergency_insert ON maritime.emergency_calls FOR INSERT WITH CHECK (true);

ALTER TABLE maritime.alerts ENABLE ROW LEVEL SECURITY;
CREATE POLICY alerts_read_all ON maritime.alerts FOR SELECT USING (true);
CREATE POLICY alerts_insert ON maritime.alerts FOR INSERT WITH CHECK (true);

-- Seed critical Malta frequencies
INSERT INTO maritime.malta_frequencies (service, name, frequency_hz, mode, priority, monitored, notes)
VALUES
  ('maritime','Channel 16', 156800000, 'NFM', 'critical', true, 'Distress & Safety'),
  ('maritime','Channel 70 (DSC)', 156525000, 'DSC', 'high', true, 'Digital Selective Calling'),
  ('maritime','AIS A', 161975000, 'GMSK', 'high', true, 'AIS Channel A'),
  ('maritime','AIS B', 162025000, 'GMSK', 'high', true, 'AIS Channel B')
ON CONFLICT DO NOTHING;
