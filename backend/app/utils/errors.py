from __future__ import annotations

from typing import Any


def error_payload(detail: Any, status_code: int) -> dict[str, Any]:
    """Normalize an HTTP error while keeping the original detail for existing clients."""
    if isinstance(detail, dict):
        payload = dict(detail)
        payload.setdefault("error", payload.get("message") or f"http_{status_code}")
        payload.setdefault("message", payload.get("error"))
        payload["detail"] = detail
        return payload
    message = str(detail)
    return {
        "error": f"http_{status_code}",
        "message": message,
        "detail": detail,
    }
