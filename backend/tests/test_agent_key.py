import asyncio
import hashlib
from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.agent_key import ensure_agent_api_key
from app.core.auth import get_current_user
from app.core.config import Settings
from app.database.connection import Base
from app.database.models import models as db_models

RAW_KEY = "dbw_agent_test_key_0123456789"


def _session() -> tuple[Session, Engine]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    db = factory()
    db.add_all(
        [
            db_models.Workspace(key="one", name="One", artifacts_path="/one", is_active=True),
            db_models.Workspace(key="two", name="Two", artifacts_path="/two", is_active=True),
        ]
    )
    db.commit()
    return db, engine


def test_agent_key_is_seeded_idempotently() -> None:
    db, engine = _session()
    try:
        settings = Settings(
            auth_enabled=True,
            agent_api_key=RAW_KEY,
            agent_api_key_name="ci-agent",
            agent_api_key_role="admin",
        )

        first = ensure_agent_api_key(db, settings)
        second = ensure_agent_api_key(db, settings)

        assert first is not None and second is not None
        assert first.id == second.id
        assert db.query(db_models.ApiKey).count() == 1
        row = db.query(db_models.ApiKey).one()
        assert row.key_hash == hashlib.sha256(RAW_KEY.encode()).hexdigest()
        assert RAW_KEY not in row.key_hash
        assert row.role == "admin"
        assert row.workspace_ids == [1, 2]
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_agent_key_workspace_scope_and_role_update() -> None:
    db, engine = _session()
    try:
        settings = Settings(
            auth_enabled=True,
            agent_api_key=RAW_KEY,
            agent_api_key_role="developer",
            agent_api_key_workspace_ids=[2],
        )
        ensure_agent_api_key(db, settings)
        row = db.query(db_models.ApiKey).one()
        assert row.role == "developer"
        assert row.workspace_ids == [2]

        updated = Settings(
            auth_enabled=True,
            agent_api_key=RAW_KEY,
            agent_api_key_role="viewer",
            agent_api_key_workspace_ids=[1],
        )
        ensure_agent_api_key(db, updated)
        db.refresh(row)
        assert row.role == "viewer"
        assert row.workspace_ids == [1]
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_agent_key_revocation_is_not_undone() -> None:
    db, engine = _session()
    try:
        settings = Settings(auth_enabled=True, agent_api_key=RAW_KEY)
        key = ensure_agent_api_key(db, settings)
        assert key is not None
        key.revoked_at = datetime.now(timezone.utc)
        db.commit()

        ensure_agent_api_key(db, settings)
        db.refresh(key)
        assert key.revoked_at is not None
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_agent_key_authenticates_as_api_key_principal() -> None:
    db, engine = _session()
    try:
        settings = Settings(auth_enabled=True, agent_api_key=RAW_KEY)
        key = ensure_agent_api_key(db, settings)
        assert key is not None

        context = asyncio.run(get_current_user(token=RAW_KEY, settings=settings, db=db))

        assert context.principal_type == "api_key"
        assert context.principal_id == f"api_key:{key.id}"
        assert context.is_agent is True
        assert context.api_key_id == key.id
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
