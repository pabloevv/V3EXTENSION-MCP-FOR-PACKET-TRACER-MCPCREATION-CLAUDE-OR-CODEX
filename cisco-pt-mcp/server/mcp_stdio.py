from __future__ import annotations

import json
import sys
from typing import Any

from .results import fail
from .toolkit import PacketTracerTools, tool_result_content
from .validation import ValidationError


class MCPStdioServer:
    def __init__(self, tools: PacketTracerTools) -> None:
        self.tools = tools

    def serve_forever(self) -> None:
        while True:
            message = self._read_message()
            if message is None:
                return
            if "id" not in message:
                self._handle_notification(message)
                continue
            response = self._handle_request(message)
            self._write_message(response)

    def _handle_notification(self, message: dict[str, Any]) -> None:
        if message.get("method") == "notifications/initialized":
            return

    def _handle_request(self, message: dict[str, Any]) -> dict[str, Any]:
        request_id = message["id"]
        method = message.get("method")
        params = message.get("params", {})
        try:
            if method == "initialize":
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "cisco-pt-mcp", "version": "0.1.0"},
                    },
                }
            if method == "ping":
                return {"jsonrpc": "2.0", "id": request_id, "result": {}}
            if method == "tools/list":
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "tools": [
                            {
                                "name": tool.name,
                                "description": tool.description,
                                "inputSchema": tool.input_schema,
                            }
                            for tool in self.tools.list_tools()
                        ]
                    },
                }
            if method == "tools/call":
                tool_name = params["name"]
                arguments = params.get("arguments", {})
                try:
                    payload = self.tools.call(tool_name, arguments)
                    return {"jsonrpc": "2.0", "id": request_id, "result": tool_result_content(payload)}
                except ValidationError as exc:
                    payload = fail(str(exc), exc.code, exc.details, tool=tool_name)
                    return {"jsonrpc": "2.0", "id": request_id, "result": tool_result_content(payload, is_error=True)}
                except Exception as exc:  # noqa: BLE001
                    payload = fail(str(exc), "tool_execution_error", {"tool": tool_name}, tool=tool_name)
                    return {"jsonrpc": "2.0", "id": request_id, "result": tool_result_content(payload, is_error=True)}
            raise ValueError(f"Unsupported method: {method}")
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32603, "message": str(exc)},
            }

    def _read_message(self) -> dict[str, Any] | None:
        headers: dict[str, str] = {}
        while True:
            line = sys.stdin.buffer.readline()
            if not line:
                return None
            decoded = line.decode("utf-8").strip()
            if not decoded:
                break
            key, value = decoded.split(":", 1)
            headers[key.lower()] = value.strip()
        content_length = int(headers.get("content-length", "0"))
        if content_length <= 0:
            return None
        payload = sys.stdin.buffer.read(content_length)
        return json.loads(payload.decode("utf-8"))

    def _write_message(self, payload: dict[str, Any]) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        sys.stdout.buffer.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("utf-8"))
        sys.stdout.buffer.write(encoded)
        sys.stdout.buffer.flush()
