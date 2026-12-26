import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.postgresql import ENUM as PgEnum
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.core.registery  # noqa: F401
from app.core.database import Base, get_db
from app.main import app


@compiles(PgEnum, "sqlite")
def _compile_pg_enum_sqlite(element, compiler, **kw):
    return compiler.visit_VARCHAR(element, **kw)


def _create_test_engine():
    test_db_url = os.getenv("TEST_DATABASE_URL")
    if test_db_url:
        engine = create_engine(test_db_url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return engine, True

    pg_candidate = os.getenv(
        "POSTGRES_TEST_URL",
        "postgresql+psycopg2://youlogix:youlogix@localhost:5433/youlogix_test",
    )
    try:
        engine = create_engine(pg_candidate, pool_pre_ping=True, connect_args={"connect_timeout": 2})
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return engine, True
    except OperationalError:
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        return engine, False


@pytest.fixture
def db_env() -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    """Provide a clean test database (PostgreSQL when available, SQLite fallback)."""
    engine, is_postgres = _create_test_engine()
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    if is_postgres:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app), TestingSession
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
