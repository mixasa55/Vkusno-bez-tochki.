"""Shared fixtures."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from recipes.app import create_app
from recipes.config import Settings

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL", "postgresql://test:test@localhost:5432/recipes_test"
)


@pytest.fixture
def settings() -> Settings:
    """Settings for tests: explicit, not read from the developer machine.

    A setting that becomes required in a later work is added here
    and to .env.example in the same commit.
    """
    return Settings(
        environment="test",
        log_level="warning",
        app_version="0.0.0-test",
        database_url=TEST_DATABASE_URL,  # type: ignore[arg-type]
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    """Test client calling the application in-process."""
    with TestClient(create_app(settings=settings)) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep tests away from the machine: no application variables, no .env.

    Settings read .env from the working directory, so every test runs
    in an empty temporary directory.
    """
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def database():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run with PostgreSQL")
    assert url.endswith("/recipes_test")
    return url


@pytest.fixture(scope="session")
def accounts():
    import secrets
    from uuid import uuid4

    import psycopg

    from recipes.services.auth_service import hasher

    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("integration")
    assert url.endswith("/recipes_test")
    password = secrets.token_urlsafe(24)
    digest = hasher.hash(password)
    users = [{"login": str(uuid4()), "password": password} for _ in range(3)]
    with psycopg.connect(url, autocommit=True) as db:
        for i, u in enumerate(users):
            db.execute(
                "INSERT INTO account(login,password_hash,role) VALUES(%s,%s,%s)",
                (u["login"], digest, "reader" if i == 2 else "author"),
            )
        yield users
        for u in users:
            db.execute(
                "DELETE FROM recipe WHERE owner_id IN (SELECT id FROM account WHERE login=%s)",
                (u["login"],),
            )
            db.execute("DELETE FROM account WHERE login=%s", (u["login"],))


@pytest.fixture
def author(client, accounts):
    from uuid import uuid4

    token = client.post("/api/v1/auth/login", json=accounts[0]).json()["access_token"]
    client.headers.update({"Authorization": "Bearer " + token, "Idempotency-Key": str(uuid4())})
    return client


KNOWN_LEVELS = {"unit", "integration", "contract", "e2e"}


def pytest_collection_modifyitems(items):
    for item in items:
        level = item.path.parent.name
        if level not in KNOWN_LEVELS:
            level = "unit"
        item.add_marker(getattr(pytest.mark, level))
        if level != "unit":
            item.add_marker(pytest.mark.slow)
