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
from app.core.database import Base, get_db
from app.core.tenant_context import TenantScope
from app.main import create_app
from app.modules.identity.deps import get_current_scope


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
