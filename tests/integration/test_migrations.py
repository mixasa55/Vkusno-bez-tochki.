"""Destructive DDL runs only in an empty, temporary schema."""

import os
import subprocess
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import sql


def test_cycle(database):
    root = Path(__file__).resolve().parents[2]
    schema = "cycle_" + uuid4().hex
    with psycopg.connect(database, autocommit=True) as db:
        db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        db.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))

        def migrate(action, rev):
            subprocess.run(
                ["alembic", action, rev],
                cwd=root,
                check=True,
                env={
                    **os.environ,
                    "DATABASE_URL": database,
                    "PGOPTIONS": "-csearch_path=" + schema,
                },
            )

        try:
            for _ in range(3):
                migrate("upgrade", "head")
                assert db.execute("SELECT count(*) FROM recipe").fetchone() == (0,)
                migrate("downgrade", "base")
                assert db.execute("SELECT to_regclass('recipe')").fetchone() == (None,)
            migrate("upgrade", "0003")
            db.execute("INSERT INTO recipe(title,kind,servings,minutes) VALUES('А','fitness',1,5)")
            migrate("upgrade", "0004")
            assert db.execute("SELECT cooking_time_min FROM recipe").fetchone() == (5,)
            db.execute("UPDATE recipe SET minutes=9")
            assert db.execute("SELECT cooking_time_min FROM recipe").fetchone() == (9,)
            db.execute("UPDATE recipe SET cooking_time_min=12")
            assert db.execute("SELECT minutes FROM recipe").fetchone() == (12,)
            migrate("upgrade", "head")
            assert db.execute("SELECT cooking_time_min FROM recipe").fetchone() == (12,)
        finally:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
