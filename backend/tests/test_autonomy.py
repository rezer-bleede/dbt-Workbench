import asyncio

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.auth import WorkspaceContext
from app.database.connection import Base
from app.services.ai.action_service import ActionProposalError, AiActionService
from app.services.ai.audit_service import AiAuditService
from app.services.ai.autonomy import (
    autonomy_allows,
    classify_dbt_command,
    classify_proposal,
    classify_sql,
    classify_tool_call,
)


@pytest.mark.parametrize(
    ("sql", "expected"),
    [
        ("SELECT 1", "safe"),
        ("  with x as (select 1) select * from x", "safe"),
        ("EXPLAIN SELECT 1", "safe"),
        ("-- drop is in a comment\nSELECT 1", "safe"),
        ("/* delete */ SELECT 1", "safe"),
        ("DELETE FROM models", "high"),
        ("/* hidden */ DROP TABLE models", "high"),
        ("UPDATE models SET x = 1", "high"),
        ("INSERT INTO models VALUES (1)", "high"),
        ("CREATE TABLE x AS SELECT 1", "high"),
        ("", "high"),
    ],
)
def test_classify_sql(sql: str, expected: str) -> None:
    assert classify_sql(sql) == expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("test", "safe"),
        ("deps", "safe"),
        ("docs generate", "safe"),
        ("run", "mutating"),
        ("build", "mutating"),
        ("seed", "mutating"),
    ],
)
def test_classify_dbt_command(command: str, expected: str) -> None:
    assert classify_dbt_command(command) == expected


def test_classify_proposal() -> None:
    assert classify_proposal("sql_execute", {"sql": "select 1"}) == "safe"
    assert classify_proposal("sql_execute", {"sql": "drop table x"}) == "high"
    assert classify_proposal("dbt_run", {"command": "run"}) == "mutating"
    assert classify_proposal("unknown", {}) == "high"


@pytest.mark.parametrize(
    ("name", "arguments", "expected"),
    [
        ("list_models", {}, "safe"),
        ("get_run_logs", {"run_id": "1"}, "safe"),
        ("search_catalog", {"query": "x"}, "safe"),
        ("api_request", {"method": "GET", "path": "/models"}, "safe"),
        ("api_request", {"method": "POST", "path": "/execution/runs"}, "mutating"),
        ("run_sql", {"sql": "select 1"}, "safe"),
        ("run_sql", {"sql": "drop table x"}, "high"),
        ("run_dbt", {"command": "test"}, "safe"),
        ("run_dbt", {"command": "run"}, "mutating"),
        ("cancel_run", {"run_id": "1"}, "mutating"),
        ("unknown_tool", {}, "mutating"),
    ],
)
def test_classify_tool_call(name: str, arguments: dict, expected: str) -> None:
    assert classify_tool_call(name, arguments) == expected


def test_autonomy_matrix() -> None:
    assert autonomy_allows("manual", "safe") is False
    assert autonomy_allows("auto_safe", "safe") is True
    assert autonomy_allows("auto_safe", "mutating") is False
    assert autonomy_allows("auto_safe", "high") is False
    assert autonomy_allows("auto_all", "high") is True
    assert autonomy_allows("bogus", "safe") is False


def test_agent_confirm_is_blocked_by_manual_policy() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    try:
        audit = AiAuditService()
        setting = audit.get_or_create_workspace_settings(db, 1)
        setting.agent_autonomy = "manual"
        db.commit()

        conversation = audit.create_conversation(db, 1, user_id=None, title="agent")
        proposal = audit.create_action_proposal(
            db,
            workspace_id=1,
            conversation_id=conversation.id,
            message_id=None,
            created_by_user_id=None,
            proposal_type="sql_execute",
            payload={"sql": "SELECT 1"},
            risk_flags=["requires_confirmation"],
        )

        workspace = WorkspaceContext(id=1, key="default", name="Default", artifacts_path="/tmp")
        with pytest.raises(ActionProposalError, match="Autonomy policy"):
            asyncio.run(
                AiActionService().confirm_and_execute(
                    db=db,
                    workspace=workspace,
                    proposal=proposal,
                    user_id=None,
                    username="agent",
                    is_agent=True,
                    principal_id="api_key:1",
                )
            )
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
