from __future__ import annotations

import json
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, UTC
from typing import Any


@dataclass
class QueueOperation:
    id: str
    operation: str
    payload: dict[str, Any]
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    state: str = "pending"
    result: Any = None
    error: str | None = None
    completed_at: str | None = None


class BridgeState:
    def __init__(self, server_url: str) -> None:
        self.server_url = server_url
        self.connected = False
        self.session_started_at: float | None = None
        self.last_error: str | None = None
        self.last_source: str | None = None
        self._operations: list[QueueOperation] = []
        self._pending_by_id: dict[str, QueueOperation] = {}
        self._active_operation_id: str | None = None
        self._log: list[dict[str, Any]] = []
        self._condition = threading.Condition()

    def append_log(self, level: str, message: str, data: dict[str, Any] | None = None) -> None:
        with self._condition:
            self._append_log_locked(level, message, data)

    def _append_log_locked(self, level: str, message: str, data: dict[str, Any] | None = None) -> None:
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "level": level,
            "message": message,
        }
        if data:
            entry["data"] = data
        self._log.append(entry)
        self._log = self._log[-200:]
        self._condition.notify_all()

    def clear_log(self) -> None:
        with self._condition:
            self._log.clear()

    def get_log(self) -> list[dict[str, Any]]:
        with self._condition:
            return list(self._log)

    def connect(self, source: str = "bridge-ui") -> dict[str, Any]:
        with self._condition:
            self.connected = True
            self.session_started_at = time.time()
            self.last_error = None
            self.last_source = source
            self._append_log_locked("OK", "Bridge connected", {"source": source})
            return self.status_locked()

    def disconnect(self, source: str = "bridge-ui") -> dict[str, Any]:
        with self._condition:
            if self._active_operation_id is not None:
                active_op = self._pending_by_id.get(self._active_operation_id)
                if active_op is not None and active_op.state == "running":
                    active_op.state = "error"
                    active_op.error = "Bridge disconnected while operation was running"
                    active_op.completed_at = datetime.now(UTC).isoformat()
                    self.last_error = active_op.error
                    self._append_log_locked(
                        "ERROR",
                        f"Cancelled {active_op.operation}",
                        {"operation_id": active_op.id, "error": active_op.error},
                    )
            self.connected = False
            self._active_operation_id = None
            self.last_source = source
            self._append_log_locked("OK", "Bridge disconnected", {"source": source})
            self._condition.notify_all()
            return self.status_locked()

    def status(self) -> dict[str, Any]:
        with self._condition:
            return self.status_locked()

    def status_locked(self) -> dict[str, Any]:
        return {
            "status": "success",
            "connected": self.connected,
            "server_url": self.server_url,
            "bridge": {
                "source": self.last_source,
                "server_url": self.server_url,
            },
            "queue_depth": len([op for op in self._operations if op.state == "pending"]),
            "active_operation_id": self._active_operation_id,
            "last_error": self.last_error,
        }

    def drain_queue(self) -> int:
        with self._condition:
            cancelled = 0
            for op in self._operations:
                if op.state in ("pending", "running"):
                    op.state = "error"
                    op.error = "Manually cancelled via drain"
                    op.completed_at = datetime.now(UTC).isoformat()
                    cancelled += 1
            self._active_operation_id = None
            self._append_log_locked("WARN", f"Queue drained: {cancelled} operations cancelled")
            self._condition.notify_all()
            return cancelled

    def enqueue_operation(self, operation: str, payload: dict[str, Any]) -> QueueOperation:
        queue_operation = QueueOperation(
            id=str(uuid.uuid4()),
            operation=operation,
            payload=payload,
        )
        with self._condition:
            self._operations.append(queue_operation)
            self._pending_by_id[queue_operation.id] = queue_operation
            self._append_log_locked("CMD", f"Queued {operation}", {"operation_id": queue_operation.id, "payload": payload})
            self._condition.notify_all()
        return queue_operation

    def wait_for_result(self, operation_id: str, timeout_seconds: float = 15.0) -> Any:
        end_time = time.time() + timeout_seconds
        with self._condition:
            while True:
                op = self._pending_by_id.get(operation_id)
                if op is None:
                    raise RuntimeError(f"Operation {operation_id} does not exist")
                if op.state == "done":
                    return op.result
                if op.state == "error":
                    raise RuntimeError(op.error or "Unknown Packet Tracer bridge error")
                remaining = end_time - time.time()
                if remaining <= 0:
                    raise TimeoutError(f"Timed out waiting for operation {operation_id}")
                self._condition.wait(timeout=remaining)

    def next_operation(self) -> dict[str, Any]:
        with self._condition:
            if not self.connected:
                return {"status": "success", "connected": False, "operation": None}
            if self._active_operation_id is not None:
                return {"status": "success", "connected": True, "operation": None}
            for op in self._operations:
                if op.state == "pending":
                    op.state = "running"
                    self._active_operation_id = op.id
                    return {
                        "status": "success",
                        "connected": True,
                        "operation": {
                            "operation_id": op.id,
                            "operation_type": op.operation,
                            "payload": op.payload,
                            "created_at": op.created_at,
                        },
                    }
            return {"status": "success", "connected": True, "operation": None}

    def complete_operation(self, operation_id: str, ok: bool, result: Any = None, error: str | None = None) -> dict[str, Any]:
        with self._condition:
            op = self._pending_by_id.get(operation_id)
            if op is None:
                raise RuntimeError(f"Operation {operation_id} does not exist")
            if ok:
                op.state = "done"
                op.result = result
                op.completed_at = datetime.now(UTC).isoformat()
                self._append_log_locked("OK", f"Completed {op.operation}", {"operation_id": operation_id, "result": result})
            else:
                op.state = "error"
                op.error = error or "Unknown error"
                op.completed_at = datetime.now(UTC).isoformat()
                self.last_error = op.error
                self._append_log_locked("ERROR", f"Failed {op.operation}", {"operation_id": operation_id, "error": op.error})
            if self._active_operation_id == operation_id:
                self._active_operation_id = None
            self._condition.notify_all()
            return {
                "status": "success",
                "operation_id": operation_id,
                "completed_at": op.completed_at,
            }

    def export_snapshot(self) -> str:
        with self._condition:
            payload = {
                "status": self.status_locked(),
                "log": list(self._log),
            }
        return json.dumps(payload, ensure_ascii=True)
