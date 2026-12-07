from __future__ import annotations

import re
from typing import Any, Dict

AUTONOMY_POLICIES = ("manual", "auto_safe", "auto_all")

_SAFE_SQL_PREFIXES = ("select", "with", "show", "describe", "desc", "explain", "values")
_DESTRUCTIVE_SQL = re.compile(
    r"\b(drop|delete|truncate|alter|update|insert|create|grant|revoke|merge|call|copy|vacuum)\b",
    re.IGNORECASE,
)
_SAFE_DBT_COMMANDS = {"test", "deps", "docs generate", "parse", "compile", "ls"}


def _strip_sql_comments(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    sql = re.sub(r"--[^\n]*", " ", sql)
    return sql.strip()


def classify_sql(sql: str) -> str:
    """Return safe, mutating, or high for a SQL statement."""
    normalized = _strip_sql_comments(sql or "")
    if not normalized:
        return "high"
    if _DESTRUCTIVE_SQL.search(normalized):
        return "high"
    if normalized.lower().startswith(_SAFE_SQL_PREFIXES):
        return "safe"
    return "mutating"


def classify_dbt_command(command: str) -> str:
    return "safe" if (command or "").strip().lower() in _SAFE_DBT_COMMANDS else "mutating"


def classify_proposal(proposal_type: str, payload: Dict[str, Any]) -> str:
    if proposal_type == "sql_execute":
        return classify_sql(str(payload.get("sql") or ""))
    if proposal_type == "dbt_run":
        return classify_dbt_command(str(payload.get("command") or "run"))
    return "high"


def classify_tool_call(name: str, arguments: Dict[str, Any]) -> str:
    """Classify an MCP tool call by its likely side effects."""
    if name == "api_request":
        method = str(arguments.get("method") or "GET").upper()
        return "safe" if method == "GET" else "mutating"
    if name == "run_sql":
        return classify_sql(str(arguments.get("sql") or ""))
    if name == "run_dbt":
        return classify_dbt_command(str(arguments.get("command") or "run"))
    if name.startswith(("list_", "get_", "search_", "describe_")):
        return "safe"
    return "mutating"


def autonomy_allows(policy: str, risk: str) -> bool:
    if policy not in AUTONOMY_POLICIES:
        policy = "manual"
    if policy == "manual":
        return False
    if policy == "auto_all":
        return True
    return risk == "safe"
