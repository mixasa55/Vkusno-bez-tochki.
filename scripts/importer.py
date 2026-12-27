"""Replenish demo prices at most once per 24 hours, also after a restart."""

import time
from pathlib import Path

import psycopg
import structlog

from recipes.config import get_settings
from recipes.logging import configure_logging

settings = get_settings()
configure_logging(settings.log_level, settings.environment)
while True:
    try:
        with psycopg.connect(str(settings.database_url), connect_timeout=3) as db:
            db.execute("SELECT pg_advisory_xact_lock(17187)")
            if db.execute("""SELECT EXISTS(SELECT 1 FROM store_product)
                AND NOT EXISTS(SELECT 1 FROM price_snapshot
                WHERE collected_at>now()-interval '24 hours')""").fetchone() == (True,):
                db.execute(Path("seeds/prices.sql").read_text())
    except psycopg.Error:
        structlog.get_logger().warning("import_unavailable")
    time.sleep(60)
