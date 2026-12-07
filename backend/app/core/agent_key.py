from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.auth import Role
from app.core.config import Settings
from app.database.models import models as db_models

logger = logging.getLogger(__name__)


def _resolve_workspace_ids(db: Session, configured: List[int]) -> List[int]:
    active_ids = [
        row[0]
        for row in db.query(db_models.Workspace.id)
        .filter(db_models.Workspace.is_active.is_(True))
        .order_by(db_models.Workspace.id)
        .all()
    ]
    if not configured:
        return active_ids

    missing = [workspace_id for workspace_id in configured if workspace_id not in active_ids]
    if missing:
        logger.warning(
            "AGENT_API_KEY_WORKSPACE_IDS contains unknown or inactive workspaces: %s",
            missing,
        )
    return [workspace_id for workspace_id in configured if workspace_id in active_ids]


def ensure_agent_api_key(db: Session, settings: Settings) -> Optional[db_models.ApiKey]:
    """Seed the headless agent API key from the environment. Idempotent by key hash."""
    raw_key = (settings.agent_api_key or "").strip()
    if not raw_key:
        return None

    try:
        role = Role(settings.agent_api_key_role)
    except ValueError:
        logger.warning(
            "Invalid AGENT_API_KEY_ROLE %r; falling back to developer.",
            settings.agent_api_key_role,
        )
        role = Role.DEVELOPER

    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    workspace_ids = _resolve_workspace_ids(db, list(settings.agent_api_key_workspace_ids))
    key = db.query(db_models.ApiKey).filter(db_models.ApiKey.key_hash == key_hash).first()

    if key is None:
        key = db_models.ApiKey(
            name=settings.agent_api_key_name,
            key_prefix=f"{raw_key[:12]}…",
            key_hash=key_hash,
            role=role.value,
            workspace_ids=workspace_ids,
            created_at=datetime.now(timezone.utc),
        )
        db.add(key)
        logger.info(
            "Seeded agent API key %r for workspaces %s.",
            settings.agent_api_key_name,
            workspace_ids,
        )
    elif key.revoked_at is not None:
        logger.warning(
            "Agent API key %r is revoked; remove AGENT_API_KEY or seed a new key.",
            settings.agent_api_key_name,
        )
        return key
    else:
        key.name = settings.agent_api_key_name
        key.role = role.value
        key.workspace_ids = workspace_ids
        logger.info(
            "Updated agent API key %r for workspaces %s.",
            settings.agent_api_key_name,
            workspace_ids,
        )

    db.commit()
    db.refresh(key)
    return key
