# Maritime Forensics Database (Supabase/PostgreSQL)

This database layer powers AIS vessel tracking, emergency logging, Malta frequency allocations, RF signal storage, and alert management with forensic chain of custody.

## Prerequisites
- PostgreSQL 15+ (Supabase recommended)
- Extensions: `postgis`, `vector` (pgvector), `pgcrypto`
- Environment:
  - `SUPABASE_DB_URL` (or `DATABASE_URL`)
  - Optional: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY`

## Schema
See `database/schema/maritime_forensics.sql` for full DDL:
- `maritime.malta_frequencies`
- `maritime.vessels`
- `maritime.vessel_positions`
- `maritime.emergency_calls`
- `maritime.alerts`
- `maritime.rf_signals`
- `maritime.chain_of_custody`

## Initialize
Run the initializer to apply the schema and seed Malta frequencies:

```bash
python3 database/setup/initialize_database.py
```

## Python Integration
- Config: `database/config/supabase_config.py`
- Models: `database/models/maritime_models.py`
- Repository: `database/repositories/maritime_repository.py`
- Service: `database/services/maritime_intelligence_service.py`

## Notes
- Vector index uses `ivfflat` with cosine distance; adjust list size/params as needed.
- RLS policies included as permissive examples; tighten per your security model.
- Time-series partitioning can be added later if event volume requires it.
