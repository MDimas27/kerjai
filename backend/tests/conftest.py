"""Shared test fixtures. Uses in-memory SQLite for fast local runs.

PostgreSQL 18 integration remains the production target (ARD §6.1); local Docker
daemon was unavailable in this environment (see execution log deviation).
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models_registry  # noqa: F401
from app.core.config import get_settings
from app.core.database import Base, get_db, get_engine, get_session_factory
from app.core.security import rate_limiter
from app.core.tenant_context import TenantScope
from app.main import create_app
from app.modules.identity.deps import get_current_scope


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    rate_limiter.reset_all()
    yield
    rate_limiter.reset_all()


@pytest.fixture
def override_settings(monkeypatch):
    def _apply(**kwargs):
        for key, value in kwargs.items():
            monkeypatch.setenv(key, str(value))
        get_settings.cache_clear()
        get_engine.cache_clear()
        get_session_factory.cache_clear()
        return get_settings()

    yield _apply
    monkeypatch.undo()
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()


@pytest.fixture
def client_factory(db_session: Session):
    """Create independent TestClient instances (separate cookie jars) sharing the DB."""

    def _make() -> TestClient:
        app = create_app()

        def _override_db():
            yield db_session

        app.dependency_overrides[get_db] = _override_db
        return TestClient(app)

    return _make


@pytest.fixture
def auth_client(db_session: Session, client_factory):
    return client_factory()


@pytest.fixture
def db_session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def make_client(db_session: Session):
    def _make(scope: TenantScope) -> TestClient:
        app = create_app()

        def _override_db():
            yield db_session

        app.dependency_overrides[get_db] = _override_db
        app.dependency_overrides[get_current_scope] = lambda: scope
        return TestClient(app)

    return _make
