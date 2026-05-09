"""
Shared pytest fixtures for integration tests.

Provides a SQLite in-memory database as a drop-in replacement for the
testcontainers PostgreSQL container, so tests can run without Docker
network access.
"""

import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, create_engine

from db.models import metadata
from tests.seed_presets import seed_evaluation_presets


@pytest.fixture(scope="session")
def sqlite_engine():
    """Create a SQLite in-memory engine with all tables and presets.

    Uses StaticPool so the same in-memory database is shared across
    threads (required because TestClient runs requests in a separate thread).
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    metadata.create_all(engine)
    seed_evaluation_presets(engine)
    return engine


@pytest.fixture(scope="session")
def seeded_engine(sqlite_engine):
    """Seed the SQLite engine with demo data and return it."""
    from seeds.seed_demo import seed_from_data, load_demo_json
    import seeds.seed_demo as seed_module

    original_get_engine = seed_module.get_engine
    seed_module.get_engine = lambda: sqlite_engine
    try:
        demo_data = load_demo_json()
        seed_from_data(demo_data)
    finally:
        seed_module.get_engine = original_get_engine

    return sqlite_engine
