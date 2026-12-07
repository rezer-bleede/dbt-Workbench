import logging

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)


def ensure_runs_logs_column(engine: Engine) -> None:
    """Ensure the runs.logs column exists for legacy databases."""
    inspector = inspect(engine)
    if not inspector.has_table("runs"):
        return

    columns = {column["name"] for column in inspector.get_columns("runs")}
    if "logs" in columns:
        return

    column_type = "JSON"
    with engine.begin() as connection:
        connection.execute(text(f"ALTER TABLE runs ADD COLUMN logs {column_type}"))
    logger.info("Added logs column to runs table.")


def ensure_ai_deeprelay_model_column(engine: Engine) -> None:
    """Ensure ai_workspace_settings.default_model_deeprelay exists for legacy databases."""
    inspector = inspect(engine)
    if not inspector.has_table("ai_workspace_settings"):
        return

    columns = {column["name"] for column in inspector.get_columns("ai_workspace_settings")}
    if "default_model_deeprelay" in columns:
        return

    with engine.begin() as connection:
        connection.execute(
            text("ALTER TABLE ai_workspace_settings ADD COLUMN default_model_deeprelay VARCHAR")
        )
    logger.info("Added default_model_deeprelay column to ai_workspace_settings table.")


def ensure_ai_agent_autonomy_column(engine: Engine) -> None:
    """Ensure ai_workspace_settings.agent_autonomy exists for legacy databases."""
    inspector = inspect(engine)
    if not inspector.has_table("ai_workspace_settings"):
        return

    columns = {column["name"] for column in inspector.get_columns("ai_workspace_settings")}
    if "agent_autonomy" in columns:
        return

    with engine.begin() as connection:
        connection.execute(
            text("ALTER TABLE ai_workspace_settings ADD COLUMN agent_autonomy VARCHAR DEFAULT 'auto_safe'")
        )
    logger.info("Added agent_autonomy column to ai_workspace_settings table.")


def ensure_ai_conversation_api_key_column(engine: Engine) -> None:
    """Ensure ai_conversations.api_key_id exists for legacy databases."""
    inspector = inspect(engine)
    if not inspector.has_table("ai_conversations"):
        return

    columns = {column["name"] for column in inspector.get_columns("ai_conversations")}
    if "api_key_id" in columns:
        return

    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE ai_conversations ADD COLUMN api_key_id INTEGER"))
    logger.info("Added api_key_id column to ai_conversations table.")


def ensure_schedules_custom_command_column(engine: Engine) -> None:
    """Ensure the schedules.custom_command column exists for legacy databases."""
    inspector = inspect(engine)
    if not inspector.has_table("schedules"):
        return

    columns = {column["name"] for column in inspector.get_columns("schedules")}
    if "custom_command" in columns:
        return

    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE schedules ADD COLUMN custom_command VARCHAR"))
    logger.info("Added custom_command column to schedules table.")
