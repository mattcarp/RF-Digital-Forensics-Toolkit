#!/usr/bin/env python3
"""
Deploy RF Forensics Database Schema
Runs migrations and sets up the complete database structure
"""
from __future__ import annotations

import sys
import logging
from pathlib import Path

from database.config.supabase_config import get_pg_connection
from database.config.database_settings import DatabaseSettings

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = ROOT / "database" / "migrations"


def run_migration_file(conn, migration_file: Path) -> None:
    """
    Run a single migration SQL file

    Args:
        conn: Database connection
        migration_file: Path to migration SQL file
    """
    logger.info(f"Running migration: {migration_file.name}")

    sql = migration_file.read_text()

    try:
        with conn.cursor() as cur:
            cur.execute(sql)
        logger.info(f"✅ Migration {migration_file.name} completed successfully")
    except Exception as e:
        logger.error(f"❌ Migration {migration_file.name} failed: {e}")
        raise


def deploy_schema(dry_run: bool = False) -> None:
    """
    Deploy the complete RF forensics schema

    Args:
        dry_run: If True, only show what would be done without executing
    """
    logger.info("=" * 60)
    logger.info("RF Digital Forensics - Database Schema Deployment")
    logger.info("=" * 60)

    # Validate settings
    settings = DatabaseSettings.from_env()
    if not settings.validate():
        logger.error("Database settings validation failed")
        sys.exit(1)

    if dry_run:
        logger.info("DRY RUN MODE - No changes will be made")
        logger.info(f"Would connect to: {settings.database_url.split('@')[0]}@***")
        return

    # Get database connection
    try:
        conn = get_pg_connection()
        logger.info("✅ Database connection established")
    except Exception as e:
        logger.error(f"❌ Failed to connect to database: {e}")
        sys.exit(1)

    # Get migration files in order
    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))

    if not migration_files:
        logger.warning(f"No migration files found in {MIGRATIONS_DIR}")
        return

    logger.info(f"Found {len(migration_files)} migration files")

    # Run migrations
    for migration_file in migration_files:
        try:
            run_migration_file(conn, migration_file)
        except Exception as e:
            logger.error(f"Migration failed. Stopping deployment.")
            conn.close()
            sys.exit(1)

    conn.close()

    logger.info("=" * 60)
    logger.info("✅ Schema deployment completed successfully!")
    logger.info("=" * 60)
    logger.info("")
    logger.info("Next steps:")
    logger.info("1. Change the default admin password!")
    logger.info("2. Run tests: pytest tests/test_database.py")
    logger.info("3. Configure your application to use the database")
    logger.info("")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="Deploy RF Forensics Database Schema")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without making changes",
    )

    args = parser.parse_args()

    try:
        deploy_schema(dry_run=args.dry_run)
    except KeyboardInterrupt:
        logger.info("\n❌ Deployment cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
