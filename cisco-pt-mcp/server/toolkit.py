from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

from .bridge_state import BridgeState
from .catalog import Catalogs
from .results import ok
from .validation import CatalogValidator, ValidationError, validate_cli_mode, validate_ipv4, validate_subnet_mask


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
        self.validator = CatalogValidator(catalogs)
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
                handler=self._check_connection,
            ),
            "pt_get_device_count": ToolDefinition(
                name="pt_get_device_count",
                description="Execute ipc.network().getDeviceCount() through the Packet Tracer bridge.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._get_device_count,
            ),
            "pt_add_device": ToolDefinition(
                name="pt_add_device",
                description="Add one validated device to the Packet Tracer workspace.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_model": {"type": "string"},
                        "device_name": {"type": "string"},
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "physical_modules": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "module_id": {"type": "string"},
                                    "slot_index": {"type": "integer"},
                                    "remove_existing": {"type": "boolean"},
                                },
                                "required": ["module_id", "slot_index"],
                                "additionalProperties": False,
                            },
                        },
                    },
                    "required": ["device_model", "device_name", "x", "y"],
                    "additionalProperties": False,
                },
                handler=self._add_device,
            ),
            "pt_connect_devices": ToolDefinition(
                name="pt_connect_devices",
                description="Connect two existing devices through validated ports and a validated cable type.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "left_device": {"type": "string"},
                        "left_model": {"type": "string"},
                        "left_port": {"type": "string"},
                        "right_device": {"type": "string"},
                        "right_model": {"type": "string"},
                        "right_port": {"type": "string"},
                        "cable_type": {"type": "string"},
                        "auto_activate": {"type": "boolean"},
                    },
                    "required": ["left_device", "left_model", "left_port", "right_device", "right_model", "right_port", "cable_type"],
                    "additionalProperties": False,
                },
                handler=self._connect_devices,
            ),
            "pt_send_cli_commands": ToolDefinition(
                name="pt_send_cli_commands",
                description="Send validated CLI commands with mode normalization for routers and switches.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device": {"type": "string"},
                        "device_model": {"type": "string"},
                        "commands": {"type": "array", "items": {"type": "string"}},
                        "mode": {"type": "string", "enum": ["exec", "config"]},
                    },
                    "required": ["device", "device_model", "commands", "mode"],
                    "additionalProperties": False,
                },
                handler=self._send_cli_commands,
            ),
            "pt_prepare_device_modules": ToolDefinition(
                name="pt_prepare_device_modules",
                description="Install or replace physical modules on an existing device using a validated slot plan.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_name": {"type": "string"},
                        "device_model": {"type": "string"},
                        "physical_modules": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "module_id": {"type": "string"},
                                    "slot_index": {"type": "integer"},
                                    "remove_existing": {"type": "boolean"},
                                },
                                "required": ["module_id", "slot_index"],
                                "additionalProperties": False,
                            },
                        },
                    },
                    "required": ["device_name", "device_model", "physical_modules"],
                    "additionalProperties": False,
                },
                handler=self._prepare_device_modules,
            ),
            "pt_configure_pc_ip": ToolDefinition(
                name="pt_configure_pc_ip",
                description="Configure PC or laptop addressing through validated static IPv4 fields or DHCP mode.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_name": {"type": "string"},
                        "device_model": {"type": "string"},
                        "port": {"type": "string"},
                        "dhcp": {"type": "boolean"},
                        "ip_address": {"type": "string"},
                        "subnet_mask": {"type": "string"},
                        "default_gateway": {"type": "string"},
                        "dns_server": {"type": "string"},
                    },
                    "required": ["device_name", "device_model"],
                    "additionalProperties": False,
                },
                handler=self._configure_pc_ip,
            ),
            "pt_ping": ToolDefinition(
                name="pt_ping",
                description="Run an ICMP ping from one Packet Tracer device to a destination IP.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "source_device": {"type": "string"},
                        "source_port": {"type": "string"},
                        "destination_ip": {"type": "string"},
                        "count": {"type": "integer", "minimum": 1},
                        "timeout_ms": {"type": "integer", "minimum": 100},
                        "wait_ms": {"type": "integer", "minimum": 0},
                    },
                    "required": ["source_device", "destination_ip"],
                    "additionalProperties": False,
                },
                handler=self._ping,
            ),
            "pt_get_topology": ToolDefinition(
                name="pt_get_topology",
                description="Return current Packet Tracer topology as structured JSON.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._get_topology,
            ),
            "pt_clear_workspace": ToolDefinition(
                name="pt_clear_workspace",
                description="Remove all devices from current Packet Tracer logical workspace.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._clear_workspace,
            ),
            "pt_export_topology": ToolDefinition(
                name="pt_export_topology",
                description="Export current topology metadata as JSON.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._export_topology,
            ),
            "pt_validate": ToolDefinition(
                name="pt_validate",
                description="Run connection and topology consistency checks against current workspace.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "checks": {"type": "array", "items": {"type": "string"}},
                    },
                    "additionalProperties": False,
                },
                handler=self._validate_topology,
            ),
        }

    def _require_connected(self) -> None:
        if not self.bridge_state.status()["connected"]:
            raise RuntimeError("Packet Tracer bridge is not connected")

    def _queue_operation(self, operation_type: str, payload: dict[str, Any], timeout_seconds: float = 30.0) -> Any:
        self._require_connected()
        operation = self.bridge_state.enqueue_operation(operation_type, payload)
        return self.bridge_state.wait_for_result(operation.id, timeout_seconds=timeout_seconds)

    def _bridge_metadata(self) -> dict[str, Any]:
        status = self.bridge_state.status()
        bridge = status.get("bridge", {})
        return {
            "source": bridge.get("source"),
            "server_url": bridge.get("server_url"),
        }

    def _check_connection(self, _: dict[str, Any]) -> dict[str, Any]:
        status = self.bridge_state.status()
        return ok(
            "Bridge connection status retrieved",
            data={
                "connected": status["connected"],
                "bridge": self._bridge_metadata(),
            },
            connected=status["connected"],
            bridge=self._bridge_metadata(),
        )

    def _get_device_count(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_operation("get_device_count", {"ipc_call": "ipc.network().getDeviceCount()"})
        device_count = int(result["device_count"])
        return ok(
            "Device count retrieved from Packet Tracer",
            data={"device_count": device_count},
            connected=True,
            device_count=device_count,
            bridge=self._bridge_metadata(),
        )

    def _get_topology(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_operation("get_topology", {})
        return ok(
            "Topology retrieved from Packet Tracer",
            data=result,
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _clear_workspace(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_operation("clear_workspace", {}, timeout_seconds=120.0)
        return ok(
            "Workspace cleared",
            data=result,
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _add_device(self, arguments: dict[str, Any]) -> dict[str, Any]:
        model = self.validator.resolve_model(str(arguments["device_model"]))
        device_name = self.validator.validate_device_name(str(arguments["device_name"]))
        x = self.validator.validate_device_position(arguments["x"], "x")
        y = self.validator.validate_device_position(arguments["y"], "y")
        topology = self._get_topology_snapshot()
        self.validator.ensure_device_name_available(device_name, topology)
        meta = self.validator.get_device_meta(model)
        module_plan = self.validator.validate_module_plan(model, arguments.get("physical_modules"))
        result = self._queue_operation(
            "add_device",
            {
                "device_model": model,
                "device_name": device_name,
                "x": x,
                "y": y,
                "device_type_code": meta["device_type_code"],
                "physical_modules": module_plan,
            },
            timeout_seconds=120.0,
        )
        return ok("Device added", data=result, connected=True, bridge=self._bridge_metadata())

    def _connect_devices(self, arguments: dict[str, Any]) -> dict[str, Any]:
        left_model = self.validator.resolve_model(str(arguments["left_model"]))
        right_model = self.validator.resolve_model(str(arguments["right_model"]))
        topology = self._get_topology_snapshot()
        left_device_name = str(arguments["left_device"]).strip()
        right_device_name = str(arguments["right_device"]).strip()
        self.validator.ensure_device_name_present_once(left_device_name, topology)
        self.validator.ensure_device_name_present_once(right_device_name, topology)
        left_port = self.validator.validate_port(left_model, str(arguments["left_port"]))
        right_port = self.validator.validate_port(right_model, str(arguments["right_port"]))
        cable_type = self.validator.validate_cable(str(arguments["cable_type"]))
        left_meta = self.validator.get_device_meta(left_model)
        right_meta = self.validator.get_device_meta(right_model)
        result = self._queue_operation(
            "connect_devices",
            {
                "left_device": left_device_name,
                "left_port": left_port,
                "left_model": left_model,
                "left_supports_cli": bool(left_meta.get("supports_cli", False)),
                "right_device": right_device_name,
                "right_port": right_port,
                "right_model": right_model,
                "right_supports_cli": bool(right_meta.get("supports_cli", False)),
                "cable_type": cable_type,
                "auto_activate": bool(arguments.get("auto_activate", True)),
            },
            timeout_seconds=120.0,
        )
        return ok("Devices connected", data=result, connected=True, bridge=self._bridge_metadata())

    def _configure_pc_ip(self, arguments: dict[str, Any]) -> dict[str, Any]:
        model = self.validator.resolve_model(str(arguments["device_model"]))
        device_name = self.validator.validate_device_name(str(arguments["device_name"]))
        port_name = str(arguments.get("port") or "FastEthernet0")
        self.validator.validate_port(model, port_name)
        dhcp = bool(arguments.get("dhcp", False))
        default_gateway = arguments.get("default_gateway")
        dns_server = arguments.get("dns_server")
        ip_address = None
        subnet_mask = None
        if dhcp:
            if any(key in arguments for key in ["ip_address", "subnet_mask", "default_gateway", "dns_server"]):
                raise ValidationError("invalid_pc_config", "DHCP mode cannot be combined with static IP fields")
        else:
            if "ip_address" not in arguments or "subnet_mask" not in arguments:
                raise ValidationError("invalid_pc_config", "Static mode requires ip_address and subnet_mask")
            ip_address = validate_ipv4(str(arguments["ip_address"]), "ip_address")
            subnet_mask = validate_subnet_mask(str(arguments["subnet_mask"]))
            if default_gateway:
                default_gateway = validate_ipv4(str(default_gateway), "default_gateway")
            if dns_server:
                dns_server = validate_ipv4(str(dns_server), "dns_server")
        result = self._queue_operation(
            "configure_pc_ip",
            {
                "device_name": device_name,
                "port": port_name,
                "dhcp": dhcp,
                "ip_address": ip_address,
                "subnet_mask": subnet_mask,
                "default_gateway": default_gateway,
                "dns_server": dns_server,
            },
        )
        return ok("PC IP configuration applied", data=result, connected=True, bridge=self._bridge_metadata())

    def _ping(self, arguments: dict[str, Any]) -> dict[str, Any]:
        source_device = self.validator.validate_device_name(str(arguments["source_device"]))
        source_port = str(arguments.get("source_port") or "FastEthernet0")
        destination_ip = validate_ipv4(str(arguments["destination_ip"]), "destination_ip")
        count = int(arguments.get("count", 4))
        timeout_ms = int(arguments.get("timeout_ms", 1000))
        wait_ms = int(arguments.get("wait_ms", 250))
        result = self._queue_operation(
            "ping",
            {
                "source_device": source_device,
                "source_port": source_port,
                "destination_ip": destination_ip,
                "count": count,
                "timeout_ms": timeout_ms,
                "wait_ms": wait_ms,
            },
            timeout_seconds=max(30.0, (count * (timeout_ms + wait_ms)) / 1000.0 + 5.0),
        )
        return ok("Ping completed", data=result, connected=True, bridge=self._bridge_metadata())

    def _send_cli_commands(self, arguments: dict[str, Any]) -> dict[str, Any]:
        model = self.validator.resolve_model(str(arguments["device_model"]))
        self.validator.validate_cli_capability(model)
        mode = validate_cli_mode(str(arguments["mode"]))
        commands = [str(command).strip() for command in arguments["commands"] if str(command).strip()]
        if not commands:
            raise ValidationError("empty_cli_commands", "At least one CLI command is required")
        wrapped_commands = self._normalize_cli_commands(commands, mode)
        result = self._queue_operation(
            "send_cli_commands",
            {
                "device_name": str(arguments["device"]).strip(),
                "mode": mode,
                "command_steps": wrapped_commands,
                "raw_commands": commands,
            },
            timeout_seconds=90.0,
        )
        return ok("CLI commands sent", data=result, connected=True, bridge=self._bridge_metadata())

    def _prepare_device_modules(self, arguments: dict[str, Any]) -> dict[str, Any]:
        model = self.validator.resolve_model(str(arguments["device_model"]))
        device_name = self.validator.validate_device_name(str(arguments["device_name"]))
        module_plan = self.validator.validate_module_plan(model, arguments["physical_modules"])
        result = self._queue_operation(
            "prepare_device_modules",
            {
                "device_name": device_name,
                "device_model": model,
                "physical_modules": module_plan,
            },
            timeout_seconds=120.0,
        )
        return ok("Device modules prepared", data=result, connected=True, bridge=self._bridge_metadata())

    def _export_topology(self, _: dict[str, Any]) -> dict[str, Any]:
        topology = self._get_topology({})
        return ok(
            "Topology exported",
            data=topology["data"],
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _validate_topology(self, arguments: dict[str, Any]) -> dict[str, Any]:
        topology = self._queue_operation("get_topology", {})
        checks = arguments.get("checks") or ["bridge_connection", "device_names", "links"]
        findings: list[dict[str, Any]] = []
        if not self.bridge_state.status()["connected"]:
            findings.append({"check": "bridge_connection", "status": "error", "message": "Bridge disconnected"})
        else:
            findings.append({"check": "bridge_connection", "status": "success", "message": "Bridge connected"})
        device_names = [device["name"] for device in topology.get("devices", [])]
        if len(device_names) != len(set(device_names)):
            findings.append({"check": "device_names", "status": "error", "message": "Duplicate device names detected"})
        else:
            findings.append({"check": "device_names", "status": "success", "message": "Device names are unique"})
        findings.append({"check": "links", "status": "success", "message": "Topology retrieved", "link_count": len(topology.get("links", []))})
        if topology.get("raw_link_count") != topology.get("link_count"):
            findings.append({
                "check": "raw_link_count_alignment",
                "status": "warning",
                "message": "Packet Tracer raw link count differs from extracted usable links",
                "raw_link_count": topology.get("raw_link_count"),
                "extracted_link_count": topology.get("link_count"),
            })
        return ok(
            "Topology validation completed",
            data={
                "checks": checks,
                "findings": findings,
                "topology_summary": {
                    "device_count": topology.get("device_count", 0),
                    "link_count": topology.get("link_count", 0),
                },
            },
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _normalize_cli_commands(self, commands: list[str], mode: str) -> list[dict[str, str]]:
        normalized = [
            {"command": "end", "mode": ""},
            {"command": "enable", "mode": "user"},
        ]
        if mode == "config":
            normalized.append({"command": "configure terminal", "mode": "enable"})
            normalized.extend({"command": command, "mode": ""} for command in commands)
            normalized.extend([
                {"command": "end", "mode": ""},
                {"command": "write memory", "mode": "enable"},
            ])
            return normalized
        normalized.extend({"command": command, "mode": ""} for command in commands)
        return normalized

    def _get_topology_snapshot(self) -> dict[str, Any]:
        return self._queue_operation("get_topology", {})


def tool_result_content(payload: dict[str, Any], is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=True)}],
        "structuredContent": payload,
        "isError": is_error,
    }
