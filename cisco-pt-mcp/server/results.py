from __future__ import annotations

from typing import Any


def ok(message: str, data: dict[str, Any] | None = None, **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "status": "success",
        "message": message,
        "data": data or {},
    }
    payload.update(extra)
    return payload


def fail(message: str, code: str, data: dict[str, Any] | None = None, **extra: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "status": "error",
        "message": message,
        "error": {
            "code": code,
            "details": data or {},
        },
    }
    payload.update(extra)
    return payload
