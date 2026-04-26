from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

from .bridge_state import BridgeState
from .catalog import Catalogs


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[[dict[str, Any]], dict[str, Any]]


class PacketTracerTools:
    def __init__(self, bridge_state: BridgeState, catalogs: Catalogs) -> None:
        self.bridge_state = bridge_state
        self.catalogs = catalogs
        self._definitions = self._build_definitions()

    def list_tools(self) -> list[ToolDefinition]:
        return list(self._definitions.values())

    def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        tool = self._definitions.get(name)
        if tool is None:
            raise ValueError(f"Unknown tool: {name}")
        return tool.handler(arguments)

    def _build_definitions(self) -> dict[str, ToolDefinition]:
        return {
            "pt_check_connection": ToolDefinition(
                name="pt_check_connection",
                description="Check whether the Packet Tracer bridge UI is currently connected.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=lambda _: {
                    "status": "success",
                    "connected": self.bridge_state.status()["connected"],
                },
            ),
            "pt_get_device_count": ToolDefinition(
                name="pt_get_device_count",
                description="Execute ipc.network().getDeviceCount() through the Packet Tracer bridge.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._get_device_count,
            ),
            "pt_add_device": ToolDefinition(
                name="pt_add_device",
                description="Validated device creation. Declared now, reserved for post-MVP implementation.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_type": {"type": "string"},
                        "device_name": {"type": "string"},
                    },
                    "required": ["device_type", "device_name"],
                    "additionalProperties": False,
                },
                handler=self._not_implemented_yet,
            ),
            "pt_connect_devices": ToolDefinition(
                name="pt_connect_devices",
                description="Validated cabling operation using catalog-backed device ports. Reserved for post-MVP implementation.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "left_device": {"type": "string"},
                        "left_port": {"type": "string"},
                        "right_device": {"type": "string"},
                        "right_port": {"type": "string"},
                        "cable_type": {"type": "string"},
                    },
                    "required": ["left_device", "left_port", "right_device", "right_port", "cable_type"],
                    "additionalProperties": False,
                },
                handler=self._not_implemented_yet,
            ),
            "pt_send_cli_commands": ToolDefinition(
                name="pt_send_cli_commands",
                description="Execute validated CLI commands with mode normalization. Reserved for post-MVP implementation.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_name": {"type": "string"},
                        "commands": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["device_name", "commands"],
                    "additionalProperties": False,
                },
                handler=self._not_implemented_yet,
            ),
            "pt_configure_pc_ip": ToolDefinition(
                name="pt_configure_pc_ip",
                description="Configure PC addressing through validated fields. Reserved for post-MVP implementation.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_name": {"type": "string"},
                        "ip_address": {"type": "string"},
                        "subnet_mask": {"type": "string"},
                        "default_gateway": {"type": "string"},
                    },
                    "required": ["device_name", "ip_address", "subnet_mask"],
                    "additionalProperties": False,
                },
                handler=self._not_implemented_yet,
            ),
            "pt_export_topology": ToolDefinition(
                name="pt_export_topology",
                description="Export current topology metadata. Reserved for post-MVP implementation.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._not_implemented_yet,
            ),
            "pt_validate": ToolDefinition(
                name="pt_validate",
                description="Run topology validation checks. Reserved for post-MVP implementation.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "checks": {"type": "array", "items": {"type": "string"}},
                    },
                    "additionalProperties": False,
                },
                handler=self._not_implemented_yet,
            ),
        }

    def _require_connected(self) -> None:
        if not self.bridge_state.status()["connected"]:
            raise RuntimeError("Packet Tracer bridge is not connected")

    def _get_device_count(self, _: dict[str, Any]) -> dict[str, Any]:
        self._require_connected()
        operation = self.bridge_state.enqueue_operation("get_device_count", {"ipc_call": "ipc.network().getDeviceCount()"})
        result = self.bridge_state.wait_for_result(operation.id)
        return {
            "status": "success",
            "connected": True,
            "device_count": int(result["device_count"]),
        }

    def _not_implemented_yet(self, arguments: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "not_implemented",
            "message": "This tool is declared for the post-MVP roadmap and is intentionally blocked until the MVP is tested.",
            "arguments": arguments,
        }


def tool_result_content(payload: dict[str, Any], is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=True)}],
        "structuredContent": payload,
        "isError": is_error,
    }
