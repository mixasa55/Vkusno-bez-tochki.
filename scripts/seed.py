"""Load demo fixtures once. Pass --prices to simulate a new import."""

import sys
from pathlib import Path

import psycopg

from recipes.config import get_settings

with psycopg.connect(str(get_settings().database_url)) as conn:
    conn.execute(Path("seeds/demo.sql").read_text())
    if (
        "--prices" in sys.argv
        or not conn.execute("SELECT 1 FROM price_snapshot LIMIT 1").fetchone()
    ):
        conn.execute(Path("seeds/prices.sql").read_text())
