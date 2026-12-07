import asyncio
from typing import Any, AsyncIterator, Dict, List

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.auth import WorkspaceContext
from app.database.connection import Base
from app.database.models import models as db_models
from app.services.ai.audit_service import AiAuditService
from app.services.ai.orchestrator import AiOrchestrator
from app.services.ai.provider_base import AiEvent, AiProviderRequest


class FakeProvider:
    supports_tools = True

    def __init__(self, tool_name: str, arguments: str) -> None:
        self.tool_name = tool_name
        self.arguments = arguments
        self.calls = 0

    async def stream_chat(self, request: AiProviderRequest) -> AsyncIterator[AiEvent]:
        self.calls += 1
        if self.calls == 1:
            yield AiEvent(
                event="tool_call",
                data={"id": "call_1", "name": self.tool_name, "arguments": self.arguments},
            )
        else:
            yield AiEvent(event="token", data={"text": "done"})


class FakeBelt:
    schemas = [
        {
            "type": "function",
            "function": {
                "name": "list_models",
                "description": "List models",
                "parameters": {"type": "object", "properties": {}},
            },
        }
    ]

    def __init__(self) -> None:
        self.calls: List[Dict[str, Any]] = []

    async def call(self, name: str, arguments: dict) -> str:
        self.calls.append({"name": name, "arguments": arguments})
        return '[{"name": "m1"}]'

    async def __aexit__(self, exc_type, exc, tb) -> None:
        return None


def _setup(provider: FakeProvider, belt: FakeBelt) -> tuple[Any, WorkspaceContext, int, AiOrchestrator]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    db.add(db_models.Workspace(key="one", name="One", artifacts_path="/tmp", is_active=True))
    db.commit()

    conversation = AiAuditService().create_conversation(db, 1, user_id=None, title="t")
    orchestrator = AiOrchestrator()
    orchestrator._build_provider = lambda **kwargs: provider  # type: ignore[method-assign]

    async def fake_open_tool_belt(db_session, workspace):
        return belt

    orchestrator._open_tool_belt = fake_open_tool_belt  # type: ignore[method-assign]
    workspace = WorkspaceContext(id=1, key="one", name="One", artifacts_path="/tmp")
    return db, workspace, conversation.id, orchestrator


async def _collect(generator) -> List[AiEvent]:
    return [event async for event in generator]


def test_safe_tool_call_executes_and_loops() -> None:
    provider = FakeProvider("list_models", "{}")
    belt = FakeBelt()
    db, workspace, conversation_id, orchestrator = _setup(provider, belt)

    events = asyncio.run(
        _collect(
            orchestrator.stream_chat(
                db=db,
                workspace=workspace,
                user_id=None,
                username="agent",
                conversation_id=conversation_id,
                prompt="list models",
                requested_context={},
            )
        )
    )

    assert belt.calls == [{"name": "list_models", "arguments": {}}]
    assert any(event.event == "tool_result" and event.data["status"] == "ok" for event in events)
    assert any(event.event == "token" and event.data["text"] == "done" for event in events)
    assert provider.calls == 2


def test_mutating_tool_is_proposed_not_executed_for_humans() -> None:
    provider = FakeProvider("run_sql", '{"sql": "DROP TABLE models"}')
    belt = FakeBelt()
    db, workspace, conversation_id, orchestrator = _setup(provider, belt)

    events = asyncio.run(
        _collect(
            orchestrator.stream_chat(
                db=db,
                workspace=workspace,
                user_id=1,
                username="human",
                conversation_id=conversation_id,
                prompt="drop it",
                requested_context={},
            )
        )
    )

    assert belt.calls == []
    assert any(event.event == "proposal" and event.data["proposal_type"] == "sql_execute" for event in events)
    assert any(event.event == "tool_result" and event.data["status"] == "blocked" for event in events)
    assert provider.calls == 1
