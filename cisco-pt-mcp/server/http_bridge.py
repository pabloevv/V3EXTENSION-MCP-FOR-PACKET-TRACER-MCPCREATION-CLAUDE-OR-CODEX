from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from .bridge_state import BridgeState


class BridgeHTTPRequestHandler(BaseHTTPRequestHandler):
    bridge_state: BridgeState

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _set_cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._set_cors()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._send_json({"status": "success", "service": "cisco-pt-mcp", "bridge": self.bridge_state.status()})
            return
        if parsed.path == "/health":
            self._send_json({"status": "success", "service": "cisco-pt-mcp", "bridge": self.bridge_state.status()})
            return
        if parsed.path == "/bridge/status":
            self._send_json(self.bridge_state.status() | {"log": self.bridge_state.get_log()})
            return
        if parsed.path == "/queue/next":
            self._send_json(self.bridge_state.next_operation())
            return
        self._send_error(HTTPStatus.NOT_FOUND, f"Unknown path: {parsed.path}")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        body = self._read_json()
        if parsed.path == "/bridge/connect":
            self._send_json(self.bridge_state.connect(source=str(body.get("source", "bridge-ui"))))
            return
        if parsed.path == "/bridge/disconnect":
            self._send_json(self.bridge_state.disconnect(source=str(body.get("source", "bridge-ui"))))
            return
        if parsed.path == "/bridge/clear-log":
            self.bridge_state.clear_log()
            self._send_json({"status": "success"})
            return
        if parsed.path == "/queue/drain":
            cancelled = self.bridge_state.drain_queue()
            self._send_json({"status": "success", "cancelled": cancelled})
            return
        if parsed.path == "/queue/result":
            operation_id = str(body.get("operation_id", ""))
            ok = bool(body.get("ok"))
            result = body.get("result")
            error = body.get("error")
            try:
                payload = self.bridge_state.complete_operation(operation_id, ok=ok, result=result, error=error)
            except RuntimeError as exc:
                self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
                return
            self._send_json(payload)
            return
        if parsed.path == "/log":
            level = str(body.get("level", "INFO"))
            message = str(body.get("message", ""))
            data = body.get("data")
            self.bridge_state.append_log(level, message, data if isinstance(data, dict) else None)
            self._send_json({"status": "success"})
            return
        if parsed.path == "/queue/enqueue":
            op_type = str(body.get("operation", ""))
            op_payload = body.get("payload") or {}
            timeout = float(body.get("timeout", 15.0))
            if not self.bridge_state.status()["connected"]:
                self._send_error(HTTPStatus.BAD_REQUEST, "Bridge not connected")
                return
            queued = self.bridge_state.enqueue_operation(op_type, op_payload)
            try:
                result = self.bridge_state.wait_for_result(queued.id, timeout_seconds=timeout)
            except TimeoutError as exc:
                self._send_error(HTTPStatus.GATEWAY_TIMEOUT, str(exc))
                return
            except RuntimeError as exc:
                self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
                return
            self._send_json({"status": "success", "operation_id": queued.id, "result": result})
            return
        self._send_error(HTTPStatus.NOT_FOUND, f"Unknown path: {parsed.path}")

    def _read_json(self) -> dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length == 0:
            return {}
        raw = self.rfile.read(content_length)
        return json.loads(raw.decode("utf-8"))

    def _send_error(self, status: HTTPStatus, message: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self._set_cors()
        self.end_headers()
        self.wfile.write(json.dumps({"status": "error", "message": message}).encode("utf-8"))

    def _send_json(self, payload: dict[str, Any]) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self._set_cors()
        self.end_headers()
        self.wfile.write(encoded)


def create_http_server(host: str, port: int, bridge_state: BridgeState) -> ThreadingHTTPServer:
    handler = type("ConfiguredBridgeHTTPRequestHandler", (BridgeHTTPRequestHandler,), {})
    handler.bridge_state = bridge_state
    return ThreadingHTTPServer((host, port), handler)
