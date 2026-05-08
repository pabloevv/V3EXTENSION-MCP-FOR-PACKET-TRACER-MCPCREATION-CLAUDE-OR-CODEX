from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any, Callable

from .advanced import (
    ACLApplicationSpec,
    ACLRuleSpec,
    ACLSpec,
    AccessPortSpec,
    DHCPPoolSpec,
    RouterSubinterfaceSpec,
    TrunkPortSpec,
    VLANSpec,
    build_acl_config,
    build_capabilities,
    build_campus_vlan_dhcp_acl_iot_template,
    build_dhcp_pool_config,
    build_router_on_a_stick_config,
    build_vlan_switch_config,
)
from .bridge_state import BridgeState
from .catalog import Catalogs
from .neocampus import build_neocampus_university_package
from .neocampus_reports import write_status_artifacts
from .module_selection import plan_device_modules
from .results import ok
from .simple_feature_demo import build_simple_feature_demo_package, build_simple_feature_demo_profile
from .smart_university_profile import build_smart_university_profile
from .topology_spec_builder import build_topology_package_from_spec
from .validation import CatalogValidator, ValidationError, validate_cli_mode, validate_ipv4, validate_subnet_mask


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[[dict[str, Any]], dict[str, Any]]


def _module_plan_array_schema() -> dict[str, Any]:
    return {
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
    }


def _module_requirements_array_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "module_id": {"type": "string"},
                "slot_index": {"type": "integer"},
                "required_tags": {"type": "array", "items": {"type": "string"}},
                "preferred_tags": {"type": "array", "items": {"type": "string"}},
                "excluded_tags": {"type": "array", "items": {"type": "string"}},
                "preferred_module_ids": {"type": "array", "items": {"type": "string"}},
                "remove_existing": {"type": "boolean"},
                "make_primary_port": {"type": "boolean"},
                "adopt_ports": {"type": "boolean"},
            },
            "additionalProperties": False,
        },
    }


def _candidate_device_schema() -> dict[str, Any]:
    return {
        "type": "array",
        "items": {"type": "string"},
    }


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
            "pt_get_capabilities": ToolDefinition(
                name="pt_get_capabilities",
                description="Return advanced topology generation capabilities and runtime limitations.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._get_capabilities,
            ),
            "pt_get_device_count": ToolDefinition(
                name="pt_get_device_count",
                description="Execute ipc.network().getDeviceCount() through the Packet Tracer bridge.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._get_device_count,
            ),
            "pt_generate_vlan_config": ToolDefinition(
                name="pt_generate_vlan_config",
                description="Generate reusable switch VLAN, access-port, trunk-port, and management configuration.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "switch_name": {"type": "string"},
                        "vlans": {"type": "array", "items": {"type": "object"}},
                        "access_ports": {"type": "array", "items": {"type": "object"}},
                        "trunk_ports": {"type": "array", "items": {"type": "object"}},
                        "management_ip": {"type": "string"},
                        "management_mask": {"type": "string"},
                        "management_gateway": {"type": "string"},
                        "management_vlan_id": {"type": "integer"},
                    },
                    "required": ["switch_name", "vlans"],
                    "additionalProperties": False,
                },
                handler=self._generate_vlan_config,
            ),
            "pt_generate_router_on_a_stick": ToolDefinition(
                name="pt_generate_router_on_a_stick",
                description="Generate router-on-a-stick subinterface configuration.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "router_name": {"type": "string"},
                        "subinterfaces": {"type": "array", "items": {"type": "object"}},
                    },
                    "required": ["router_name", "subinterfaces"],
                    "additionalProperties": False,
                },
                handler=self._generate_router_on_a_stick,
            ),
            "pt_generate_dhcp_pools": ToolDefinition(
                name="pt_generate_dhcp_pools",
                description="Generate router DHCP pool and excluded-address configuration.",
                input_schema={
                    "type": "object",
                    "properties": {"pools": {"type": "array", "items": {"type": "object"}}},
                    "required": ["pools"],
                    "additionalProperties": False,
                },
                handler=self._generate_dhcp_pools,
            ),
            "pt_generate_acl_config": ToolDefinition(
                name="pt_generate_acl_config",
                description="Generate standard or extended ACL configuration with wildcard masks and interface attachment.",
                input_schema={
                    "type": "object",
                    "properties": {"acls": {"type": "array", "items": {"type": "object"}}},
                    "required": ["acls"],
                    "additionalProperties": False,
                },
                handler=self._generate_acl_config,
            ),
            "pt_create_topology_from_template": ToolDefinition(
                name="pt_create_topology_from_template",
                description="Generate an advanced topology template plan for future Packet Tracer execution.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "template": {"type": "string"},
                        "name": {"type": "string"},
                        "parameters": {"type": "object"},
                        "execute": {"type": "boolean"},
                    },
                    "required": ["template"],
                    "additionalProperties": False,
                },
                handler=self._create_topology_from_template,
            ),
            "pt_build_neocampus_university": ToolDefinition(
                name="pt_build_neocampus_university",
                description="Generate reusable NeoCampus University topology package and optionally execute supported runtime steps in Packet Tracer.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "execute": {"type": "boolean"},
                        "clear_workspace_first": {"type": "boolean"},
                    },
                    "additionalProperties": False,
                },
                handler=self._build_neocampus_university,
            ),
            "pt_build_simple_feature_demo": ToolDefinition(
                name="pt_build_simple_feature_demo",
                description="Generate a compact feature-demo topology package and optionally execute it in Packet Tracer.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "execute": {"type": "boolean"},
                        "clear_workspace_first": {"type": "boolean"},
                    },
                    "additionalProperties": False,
                },
                handler=self._build_simple_feature_demo,
            ),
            "pt_build_topology_from_spec": ToolDefinition(
                name="pt_build_topology_from_spec",
                description="Build an arbitrary topology package from declarative areas/devices/links/role templates and optionally execute it.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "spec": {"type": "object"},
                        "execute": {"type": "boolean"},
                        "clear_workspace_first": {"type": "boolean"},
                    },
                    "required": ["spec"],
                    "additionalProperties": False,
                },
                handler=self._build_topology_from_spec,
            ),
            "create_simple_feature_demo_topology": ToolDefinition(
                name="create_simple_feature_demo_topology",
                description="Build the compact feature-demo topology, then attempt server, wireless, IoT, and canvas automation.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "clear_workspace_first": {"type": "boolean"},
                    },
                    "additionalProperties": False,
                },
                handler=self._create_simple_feature_demo_topology,
            ),
            "create_neocampus_full_topology": ToolDefinition(
                name="create_neocampus_full_topology",
                description="Build the NeoCampus University topology end-to-end, attempt service and GUI automation, validate it, and export a status report.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "clear_workspace_first": {"type": "boolean"},
                    },
                    "additionalProperties": False,
                },
                handler=self._create_neocampus_full_topology,
            ),
            "configure_all_server_services": ToolDefinition(
                name="configure_all_server_services",
                description="Configure DHCP, DNS, MAIL, WEB, FTP, and IoT registration services on the NeoCampus servers.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._configure_all_server_services,
            ),
            "configure_dhcp_service": ToolDefinition(
                name="configure_dhcp_service",
                description="Configure the DHCP service on DHCP-SRV and verify the required pools.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._configure_dhcp_service,
            ),
            "configure_dns_service": ToolDefinition(
                name="configure_dns_service",
                description="Configure the DNS service on DNS-SRV and verify the required DNS records.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._configure_dns_service,
            ),
            "configure_mail_service": ToolDefinition(
                name="configure_mail_service",
                description="Configure SMTP, POP3, mail users, and a sample email client profile for NeoCampus.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._configure_mail_service,
            ),
            "configure_web_service": ToolDefinition(
                name="configure_web_service",
                description="Configure the NeoCampus web server content and enable HTTP/HTTPS where available.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._configure_web_service,
            ),
            "configure_ftp_service": ToolDefinition(
                name="configure_ftp_service",
                description="Configure the FTP service and required FTP users on FTP-SRV.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._configure_ftp_service,
            ),
            "configure_iot_service": ToolDefinition(
                name="configure_iot_service",
                description="Attempt to configure the IoT registration server and validate the IoT account on IOT-SRV.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._configure_iot_service,
            ),
            "configure_wireless": ToolDefinition(
                name="configure_wireless",
                description="Attempt to place/configure the NeoCampus access points and wireless clients.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._configure_wireless,
            ),
            "create_iot_devices": ToolDefinition(
                name="create_iot_devices",
                description="Attempt to place the required NeoCampus IoT devices using the Packet Tracer API.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._create_iot_devices,
            ),
            "register_iot_devices": ToolDefinition(
                name="register_iot_devices",
                description="Attempt to register placed IoT devices against IOT-SRV.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._register_iot_devices,
            ),
            "create_canvas_rectangles": ToolDefinition(
                name="create_canvas_rectangles",
                description="Attempt to create native Packet Tracer area rectangles or the closest native outline fallback.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._create_canvas_rectangles,
            ),
            "create_canvas_notes": ToolDefinition(
                name="create_canvas_notes",
                description="Create native Packet Tracer notes for the NeoCampus topology areas.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._create_canvas_notes,
            ),
            "validate_neocampus_topology": ToolDefinition(
                name="validate_neocampus_topology",
                description="Run rubric-level validation against the NeoCampus topology and its configured services.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._validate_neocampus_topology,
            ),
            "export_neocampus_status_report": ToolDefinition(
                name="export_neocampus_status_report",
                description="Write service_config_state.json, manual_remaining_steps.md, and automation_limitations.md for the current NeoCampus state.",
                input_schema={"type": "object", "properties": {}, "additionalProperties": False},
                handler=self._export_neocampus_status_report,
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
                        "available_module_ids": {"type": "array", "items": {"type": "string"}},
                        "physical_modules": _module_plan_array_schema(),
                        "module_requirements": _module_requirements_array_schema(),
                    },
                    "required": ["device_model", "device_name", "x", "y"],
                    "additionalProperties": False,
                },
                handler=self._add_device,
            ),
            "pt_add_candidate_device": ToolDefinition(
                name="pt_add_candidate_device",
                description="Add one non-catalog or candidate Packet Tracer device by trying model/type-code combinations.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_name": {"type": "string"},
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "candidate_models": _candidate_device_schema(),
                        "candidate_type_codes": {"type": "array", "items": {"type": "integer"}},
                    },
                    "required": ["device_name", "x", "y", "candidate_models", "candidate_type_codes"],
                    "additionalProperties": False,
                },
                handler=self._add_candidate_device,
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
            "pt_connect_candidate_devices": ToolDefinition(
                name="pt_connect_candidate_devices",
                description="Connect two existing devices through explicit port names when one or both are candidate devices.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "left_device": {"type": "string"},
                        "left_port": {"type": "string"},
                        "right_device": {"type": "string"},
                        "right_port": {"type": "string"},
                        "cable_type": {"type": "string"},
                        "auto_activate": {"type": "boolean"},
                    },
                    "required": ["left_device", "left_port", "right_device", "right_port", "cable_type"],
                    "additionalProperties": False,
                },
                handler=self._connect_candidate_devices,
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
                        "available_module_ids": {"type": "array", "items": {"type": "string"}},
                        "physical_modules": _module_plan_array_schema(),
                        "module_requirements": _module_requirements_array_schema(),
                    },
                    "required": ["device_name", "device_model"],
                    "additionalProperties": False,
                },
                handler=self._prepare_device_modules,
            ),
            "pt_plan_device_modules": ToolDefinition(
                name="pt_plan_device_modules",
                description="Resolve explicit or requirement-based physical modules for a validated device model and return effective ports.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_model": {"type": "string"},
                        "available_module_ids": {"type": "array", "items": {"type": "string"}},
                        "physical_modules": _module_plan_array_schema(),
                        "module_requirements": _module_requirements_array_schema(),
                    },
                    "required": ["device_model"],
                    "additionalProperties": False,
                },
                handler=self._plan_device_modules,
            ),
            "pt_configure_iot_server": ToolDefinition(
                name="pt_configure_iot_server",
                description="Create or configure an IoT-capable server and attempt to enable remote IoT registration users.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_name": {"type": "string"},
                        "device_model": {"type": "string"},
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "create_if_missing": {"type": "boolean"},
                        "dhcp": {"type": "boolean"},
                        "ip_address": {"type": "string"},
                        "subnet_mask": {"type": "string"},
                        "default_gateway": {"type": "string"},
                        "dns_server": {"type": "string"},
                        "device_service_name": {"type": "string"},
                        "registration_server": {"type": "string"},
                        "registration_ip": {"type": "string"},
                        "account_username": {"type": "string"},
                        "account_password": {"type": "string"},
                    },
                    "required": ["device_name"],
                    "additionalProperties": False,
                },
                handler=self._configure_iot_server,
            ),
            "pt_configure_iot_device": ToolDefinition(
                name="pt_configure_iot_device",
                description="Configure an existing IoT endpoint: DHCP/static addressing, wireless join, and remote IoT registration hints.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "device_name": {"type": "string"},
                        "interface_name": {"type": "string"},
                        "dhcp": {"type": "boolean"},
                        "ip_address": {"type": "string"},
                        "subnet_mask": {"type": "string"},
                        "default_gateway": {"type": "string"},
                        "dns_server": {"type": "string"},
                        "preferred_ssid": {"type": "string"},
                        "wireless_password": {"type": "string"},
                        "registration_mode": {"type": "string", "enum": ["none", "home_gateway", "remote_server"]},
                        "registration_server": {"type": "string"},
                        "registration_ip": {"type": "string"},
                        "registration_username": {"type": "string"},
                        "registration_password": {"type": "string"},
                    },
                    "required": ["device_name"],
                    "additionalProperties": False,
                },
                handler=self._configure_iot_device,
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
                description="Run an ICMP ping from one Packet Tracer source device toward a destination device or destination IP.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "source_device": {"type": "string"},
                        "source_port": {"type": "string"},
                        "destination_device": {"type": "string"},
                        "destination_port": {"type": "string"},
                        "destination_ip": {"type": "string"},
                        "count": {"type": "integer", "minimum": 1},
                        "timeout_ms": {"type": "integer", "minimum": 100},
                        "wait_ms": {"type": "integer", "minimum": 0},
                    },
                    "required": ["source_device"],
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
                    "properties": {"checks": {"type": "array", "items": {"type": "string"}}},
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
            data={"connected": status["connected"], "bridge": self._bridge_metadata()},
            connected=status["connected"],
            bridge=self._bridge_metadata(),
        )

    def _get_capabilities(self, _: dict[str, Any]) -> dict[str, Any]:
        return ok(
            "Advanced capabilities retrieved",
            data=build_capabilities(),
            connected=self.bridge_state.status()["connected"],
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

    def _generate_vlan_config(self, arguments: dict[str, Any]) -> dict[str, Any]:
        switch_name = self.validator.validate_device_name(str(arguments["switch_name"]))
        vlans = [self._parse_vlan_spec(item) for item in arguments["vlans"]]
        access_ports = [self._parse_access_port_spec(item) for item in arguments.get("access_ports", [])]
        trunk_ports = [self._parse_trunk_port_spec(item) for item in arguments.get("trunk_ports", [])]
        management_ip = validate_ipv4(str(arguments["management_ip"]), "management_ip") if arguments.get("management_ip") else None
        management_mask = validate_subnet_mask(str(arguments["management_mask"])) if arguments.get("management_mask") else None
        management_gateway = validate_ipv4(str(arguments["management_gateway"]), "management_gateway") if arguments.get("management_gateway") else None
        management_vlan_id = int(arguments["management_vlan_id"]) if arguments.get("management_vlan_id") is not None else None
        commands = build_vlan_switch_config(
            hostname=switch_name,
            vlans=vlans,
            access_ports=access_ports,
            trunk_ports=trunk_ports,
            management_ip=management_ip,
            management_mask=management_mask,
            management_gateway=management_gateway,
            management_vlan_id=management_vlan_id,
        )
        return ok(
            "VLAN configuration generated",
            data={
                "switch_name": switch_name,
                "vlans": [asdict(vlan) for vlan in vlans],
                "access_ports": [asdict(port) for port in access_ports],
                "trunk_ports": [asdict(port) for port in trunk_ports],
                "commands": commands,
            },
            bridge=self._bridge_metadata(),
        )

    def _generate_router_on_a_stick(self, arguments: dict[str, Any]) -> dict[str, Any]:
        router_name = self.validator.validate_device_name(str(arguments["router_name"]))
        subinterfaces = [self._parse_subinterface_spec(item) for item in arguments["subinterfaces"]]
        commands = build_router_on_a_stick_config(router_name, subinterfaces)
        return ok(
            "Router-on-a-stick configuration generated",
            data={
                "router_name": router_name,
                "subinterfaces": [asdict(spec) | {"interface_name": spec.interface_name} for spec in subinterfaces],
                "commands": commands,
            },
            bridge=self._bridge_metadata(),
        )

    def _generate_dhcp_pools(self, arguments: dict[str, Any]) -> dict[str, Any]:
        pools = [self._parse_dhcp_pool_spec(item) for item in arguments["pools"]]
        commands = build_dhcp_pool_config(pools)
        return ok(
            "DHCP pool configuration generated",
            data={"pools": [asdict(pool) for pool in pools], "commands": commands},
            bridge=self._bridge_metadata(),
        )

    def _generate_acl_config(self, arguments: dict[str, Any]) -> dict[str, Any]:
        acls = [self._parse_acl_spec(item) for item in arguments["acls"]]
        commands = build_acl_config(acls)
        return ok(
            "ACL configuration generated",
            data={"acls": [asdict(acl) for acl in acls], "commands": commands},
            bridge=self._bridge_metadata(),
        )

    def _create_topology_from_template(self, arguments: dict[str, Any]) -> dict[str, Any]:
        template_name = str(arguments["template"]).strip()
        execute = bool(arguments.get("execute", False))
        if template_name != "campus_vlan_dhcp_acl_iot":
            raise ValidationError(
                "unknown_template",
                f"Unknown advanced topology template: {template_name}",
                {"available_templates": sorted(self.catalogs.templates["templates"].keys())},
            )
        template = build_campus_vlan_dhcp_acl_iot_template(self.catalogs, arguments.get("parameters"))
        if execute:
            raise ValidationError(
                "advanced_execution_not_supported",
                "Advanced template runtime execution is not fully supported yet; use the generated plan and commands instead.",
                {"template": template_name, "capabilities": template.capabilities, "warnings": template.warnings},
            )
        generated_configs = {
            "router_on_a_stick": build_router_on_a_stick_config("R1", template.router_subinterfaces),
            "dhcp": build_dhcp_pool_config(template.dhcp_pools),
            "acls": build_acl_config(template.acls),
            "core_switch": build_vlan_switch_config(
                hostname="SW1",
                vlans=template.vlans,
                access_ports=[
                    AccessPortSpec("FastEthernet0/10", 30, "Server VLAN"),
                    AccessPortSpec("FastEthernet0/20", 40, "Wireless uplink"),
                ],
                trunk_ports=[
                    TrunkPortSpec("GigabitEthernet0/1", [10, 20, 30, 40, 99], native_vlan=99, description="Trunk to router"),
                    TrunkPortSpec("GigabitEthernet0/2", [10, 20, 30, 40, 99], native_vlan=99, description="Trunk to access switch"),
                ],
                management_ip="10.10.99.2",
                management_mask="255.255.255.0",
                management_gateway="10.10.99.1",
                management_vlan_id=99,
            ),
        }
        if any(device["role"] == "access_switch" for device in template.devices):
            generated_configs["access_switch"] = build_vlan_switch_config(
                hostname="SW2",
                vlans=template.vlans,
                access_ports=[
                    AccessPortSpec("FastEthernet0/1", 10, "Admin PC"),
                    AccessPortSpec("FastEthernet0/2", 20, "Student PC 1"),
                    AccessPortSpec("FastEthernet0/3", 20, "Student PC 2"),
                ],
                trunk_ports=[TrunkPortSpec("GigabitEthernet0/1", [10, 20, 30, 40, 99], native_vlan=99, description="Trunk to core")],
                management_ip="10.10.99.3",
                management_mask="255.255.255.0",
                management_gateway="10.10.99.1",
                management_vlan_id=99,
            )
        return ok(
            "Advanced topology template generated",
            data={
                "template": template.name,
                "name": arguments.get("name") or template.name,
                "execution_supported": template.execution_supported,
                "capabilities": template.capabilities,
                "warnings": template.warnings,
                "devices": template.devices,
                "links": template.links,
                "vlans": [asdict(vlan) for vlan in template.vlans],
                "router_subinterfaces": [asdict(spec) | {"interface_name": spec.interface_name} for spec in template.router_subinterfaces],
                "dhcp_pools": [asdict(pool) for pool in template.dhcp_pools],
                "acls": [asdict(acl) for acl in template.acls],
                "wireless": asdict(template.wireless) if template.wireless else None,
                "iot_devices": [asdict(device) for device in template.iot_devices],
                "validation": template.validation_commands,
                "generated_configs": generated_configs,
            },
            bridge=self._bridge_metadata(),
        )

    def _get_topology(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_operation("get_topology", {})
        return ok("Topology retrieved from Packet Tracer", data=result, connected=True, bridge=self._bridge_metadata())

    def _build_neocampus_university(self, arguments: dict[str, Any]) -> dict[str, Any]:
        package = build_neocampus_university_package()
        if not bool(arguments.get("execute", False)):
            return ok(
                "NeoCampus University package generated",
                data=package,
                connected=self.bridge_state.status()["connected"],
                bridge=self._bridge_metadata(),
            )

        if bool(arguments.get("clear_workspace_first", False)):
            self._clear_workspace({})

        execution_results = self._execute_neocampus_runtime_steps(package["runtime_operations"])

        topology = self._queue_operation("get_topology", {})
        return ok(
            "NeoCampus University supported runtime steps executed",
            data={
                "package": package,
                "executed_steps": execution_results,
                "topology": topology,
            },
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _build_simple_feature_demo(self, arguments: dict[str, Any]) -> dict[str, Any]:
        package = build_simple_feature_demo_package()
        if not bool(arguments.get("execute", False)):
            return ok(
                "Simple feature demo package generated",
                data=package,
                connected=self.bridge_state.status()["connected"],
                bridge=self._bridge_metadata(),
            )

        if bool(arguments.get("clear_workspace_first", False)):
            self._clear_workspace({})

        execution_results = self._execute_runtime_steps(package["runtime_operations"])
        topology = self._queue_operation("get_topology", {})
        return ok(
            "Simple feature demo supported runtime steps executed",
            data={"package": package, "executed_steps": execution_results, "topology": topology},
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _build_topology_from_spec(self, arguments: dict[str, Any]) -> dict[str, Any]:
        package = build_topology_package_from_spec(arguments["spec"], self.validator)
        if not bool(arguments.get("execute", False)):
            return ok(
                "Topology package generated from declarative spec",
                data=package,
                connected=self.bridge_state.status()["connected"],
                bridge=self._bridge_metadata(),
            )
        if bool(arguments.get("clear_workspace_first", False)):
            self._clear_workspace({})
        profile = package["runtime_profile"]
        execution_results = self._execute_runtime_steps(package["runtime_operations"])
        operation_results: dict[str, Any] = {
            "base_runtime": {"success": True, "executed_steps": execution_results},
        }
        if profile.get("servers"):
            operation_results["server_services"] = self._queue_operation("configure_server_services", {"profile": profile}, timeout_seconds=180.0)
        if profile.get("wireless", {}).get("access_points") or profile.get("wireless", {}).get("clients"):
            operation_results["wireless"] = self._queue_operation("configure_wireless", {"profile": profile}, timeout_seconds=180.0)
        if profile.get("iot_devices"):
            operation_results["iot_devices"] = self._queue_operation("create_iot_devices", {"profile": profile}, timeout_seconds=180.0)
            if profile.get("servers", {}).get("iot"):
                operation_results["iot_registration"] = self._queue_operation("register_iot_devices", {"profile": profile}, timeout_seconds=180.0)
        if profile.get("canvas", {}).get("areas"):
            operation_results["canvas_rectangles"] = self._queue_operation("create_canvas_rectangles", {"profile": profile}, timeout_seconds=120.0)
            operation_results["canvas_notes"] = self._queue_operation("create_canvas_notes", {"profile": profile}, timeout_seconds=120.0)
        topology = self._queue_operation("get_topology", {})
        return ok(
            "Topology spec executed",
            data={
                "package": package,
                "operation_results": operation_results,
                "topology": topology,
            },
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _execute_runtime_steps(self, runtime_operations: list[dict[str, Any]]) -> list[dict[str, Any]]:
        execution_results: list[dict[str, Any]] = []
        for step in runtime_operations:
            kind = step["kind"]
            args = step["arguments"]
            if kind == "add_device":
                execution_results.append({"kind": kind, "device": args["device_name"], "result": self._add_device(args)})
                continue
            if kind == "add_candidate_device":
                execution_results.append({"kind": kind, "device": args["device_name"], "result": self._add_candidate_device(args)})
                continue
            if kind == "connect_devices":
                execution_results.append({
                    "kind": kind,
                    "left_device": args["left_device"],
                    "right_device": args["right_device"],
                    "result": self._connect_devices(args),
                })
                continue
            if kind == "connect_candidate_devices":
                execution_results.append({
                    "kind": kind,
                    "left_device": args["left_device"],
                    "right_device": args["right_device"],
                    "result": self._connect_candidate_devices(args),
                })
                continue
            if kind == "send_cli_commands":
                execution_results.append({"kind": kind, "device": args["device"], "result": self._send_cli_commands(args)})
                continue
            if kind == "configure_pc_ip":
                execution_results.append({"kind": kind, "device": args["device_name"], "result": self._configure_pc_ip(args)})
                continue
            raise ValidationError("unsupported_runtime_step", f"Unsupported generated runtime step: {kind}")
        return execution_results

    def _execute_neocampus_runtime_steps(self, runtime_operations: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return self._execute_runtime_steps(runtime_operations)

    def _neocampus_package(self) -> dict[str, Any]:
        return build_neocampus_university_package()

    def _neocampus_profile(self) -> dict[str, Any]:
        return build_smart_university_profile()

    def _queue_neocampus_runtime_operation(self, operation_type: str, timeout_seconds: float = 120.0) -> dict[str, Any]:
        return self._queue_operation(operation_type, {"profile": self._neocampus_profile()}, timeout_seconds=timeout_seconds)

    def _dedupe_strings(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for value in values:
            if value not in seen:
                seen.add(value)
                result.append(value)
        return result

    def _build_neocampus_status_state(self, operation_results: dict[str, Any], validation: dict[str, Any]) -> dict[str, Any]:
        manual_steps: list[str] = []
        limitations: list[str] = []
        automated: list[str] = []
        attempted = sorted(operation_results.keys())

        for name, payload in operation_results.items():
            if isinstance(payload, dict):
                if payload.get("success") is True:
                    automated.append(name)
                manual_steps.extend(str(item) for item in payload.get("manual_steps", []))
                limitations.extend(str(item) for item in payload.get("limitations", []))

        topology = self._queue_operation("get_topology", {})
        state = {
            "topology_name": "neocampus_university_infrastructure",
            "automated_operations": sorted(automated),
            "attempted_operations": attempted,
            "manual_steps": self._dedupe_strings(manual_steps),
            "limitations": self._dedupe_strings(limitations),
            "operation_results": operation_results,
            "validation": validation,
            "topology_summary": {
                "device_count": topology.get("device_count", 0),
                "link_count": topology.get("link_count", 0),
            },
        }
        state["artifact_paths"] = write_status_artifacts(state)
        return state

    def _configure_all_server_services(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("configure_server_services", timeout_seconds=180.0)
        return ok("All NeoCampus server services processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _configure_dhcp_service(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("configure_dhcp_service", timeout_seconds=120.0)
        return ok("DHCP service processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _configure_dns_service(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("configure_dns_service", timeout_seconds=120.0)
        return ok("DNS service processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _configure_mail_service(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("configure_mail_service", timeout_seconds=120.0)
        return ok("Mail service processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _configure_web_service(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("configure_web_service", timeout_seconds=120.0)
        return ok("Web service processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _configure_ftp_service(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("configure_ftp_service", timeout_seconds=120.0)
        return ok("FTP service processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _configure_iot_service(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("configure_iot_service", timeout_seconds=120.0)
        return ok("IoT service processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _configure_wireless(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("configure_wireless", timeout_seconds=180.0)
        return ok("Wireless automation processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _create_iot_devices(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("create_iot_devices", timeout_seconds=180.0)
        return ok("IoT device placement processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _register_iot_devices(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("register_iot_devices", timeout_seconds=180.0)
        return ok("IoT device registration processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _create_canvas_rectangles(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("create_canvas_rectangles", timeout_seconds=120.0)
        return ok("Canvas rectangle automation processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _create_canvas_notes(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("create_canvas_notes", timeout_seconds=120.0)
        return ok("Canvas note automation processed", data=result, connected=True, bridge=self._bridge_metadata())

    def _validate_neocampus_topology(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_neocampus_runtime_operation("validate_neocampus_topology", timeout_seconds=180.0)
        return ok("NeoCampus topology validation completed", data=result, connected=True, bridge=self._bridge_metadata())

    def _export_neocampus_status_report(self, _: dict[str, Any]) -> dict[str, Any]:
        validation = self._validate_neocampus_topology({})["data"]
        state = self._build_neocampus_status_state({"validation_only": {"success": bool(validation.get("complete", False))}}, validation)
        return ok("NeoCampus status report exported", data=state, connected=True, bridge=self._bridge_metadata())

    def _create_neocampus_full_topology(self, arguments: dict[str, Any]) -> dict[str, Any]:
        package = self._neocampus_package()
        if bool(arguments.get("clear_workspace_first", False)):
            self._clear_workspace({})

        base_runtime = self._execute_neocampus_runtime_steps(package["runtime_operations"])
        service_bundle = self._configure_all_server_services({})["data"]
        wireless = self._configure_wireless({})["data"]
        iot_devices = self._create_iot_devices({})["data"]
        iot_registration = self._register_iot_devices({})["data"]
        canvas_rectangles = self._create_canvas_rectangles({})["data"]
        canvas_notes = self._create_canvas_notes({})["data"]
        validation = self._validate_neocampus_topology({})["data"]

        operation_results = {
            "base_runtime": {"success": True, "executed_steps": base_runtime},
            "server_services": service_bundle,
            "wireless": wireless,
            "iot_devices": iot_devices,
            "iot_registration": iot_registration,
            "canvas_rectangles": canvas_rectangles,
            "canvas_notes": canvas_notes,
        }
        state = self._build_neocampus_status_state(operation_results, validation)
        topology = self._queue_operation("get_topology", {})
        return ok(
            "NeoCampus full topology build completed",
            data={
                "package_name": package["name"],
                "operation_results": operation_results,
                "validation": validation,
                "artifacts": state["artifact_paths"],
                "topology": topology,
            },
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _create_simple_feature_demo_topology(self, arguments: dict[str, Any]) -> dict[str, Any]:
        package = build_simple_feature_demo_package()
        if bool(arguments.get("clear_workspace_first", False)):
            self._clear_workspace({})

        base_runtime = self._execute_neocampus_runtime_steps(package["runtime_operations"])
        service_bundle = self._queue_operation("configure_server_services", {"profile": build_simple_feature_demo_profile()}, timeout_seconds=180.0)
        wireless = self._queue_operation("configure_wireless", {"profile": build_simple_feature_demo_profile()}, timeout_seconds=180.0)
        iot_devices = self._queue_operation("create_iot_devices", {"profile": build_simple_feature_demo_profile()}, timeout_seconds=180.0)
        iot_registration = self._queue_operation("register_iot_devices", {"profile": build_simple_feature_demo_profile()}, timeout_seconds=180.0)
        canvas_rectangles = self._queue_operation("create_canvas_rectangles", {"profile": build_simple_feature_demo_profile()}, timeout_seconds=120.0)
        canvas_notes = self._queue_operation("create_canvas_notes", {"profile": build_simple_feature_demo_profile()}, timeout_seconds=120.0)
        validation = self._queue_operation("validate_neocampus_topology", {"profile": build_simple_feature_demo_profile()}, timeout_seconds=180.0)

        topology = self._queue_operation("get_topology", {})
        return ok(
            "Simple feature demo topology build completed",
            data={
                "package_name": package["name"],
                "operation_results": {
                    "base_runtime": {"success": True, "executed_steps": base_runtime},
                    "server_services": service_bundle,
                    "wireless": wireless,
                    "iot_devices": iot_devices,
                    "iot_registration": iot_registration,
                    "canvas_rectangles": canvas_rectangles,
                    "canvas_notes": canvas_notes,
                },
                "validation": validation,
                "topology": topology,
            },
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _clear_workspace(self, _: dict[str, Any]) -> dict[str, Any]:
        result = self._queue_operation("clear_workspace", {}, timeout_seconds=120.0)
        return ok("Workspace cleared", data=result, connected=True, bridge=self._bridge_metadata())

    def _add_device(self, arguments: dict[str, Any]) -> dict[str, Any]:
        model = self.validator.resolve_model(str(arguments["device_model"]))
        device_name = self.validator.validate_device_name(str(arguments["device_name"]))
        x = self.validator.validate_device_position(arguments["x"], "x")
        y = self.validator.validate_device_position(arguments["y"], "y")
        topology = self._get_topology_snapshot()
        self.validator.ensure_device_name_available(device_name, topology)
        meta = self.validator.get_device_meta(model)
        module_profile = self._resolve_module_profile(model, arguments)
        result = self._queue_operation(
            "add_device",
            {
                "device_model": model,
                "device_name": device_name,
                "x": x,
                "y": y,
                "device_type_code": meta["device_type_code"],
                "physical_modules": module_profile["physical_modules"],
            },
            timeout_seconds=120.0,
        )
        return ok(
            "Device added",
            data={
                **result,
                "module_plan": module_profile["physical_modules"],
                "selected_module_ids": module_profile["selected_module_ids"],
                "primary_port": module_profile["primary_port"],
                "effective_ports": module_profile["port_names"],
            },
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _add_candidate_device(self, arguments: dict[str, Any]) -> dict[str, Any]:
        device_name = self.validator.validate_device_name(str(arguments["device_name"]))
        x = self.validator.validate_device_position(arguments["x"], "x")
        y = self.validator.validate_device_position(arguments["y"], "y")
        candidate_models = [str(item).strip() for item in arguments.get("candidate_models", []) if str(item).strip()]
        candidate_type_codes = [int(item) for item in arguments.get("candidate_type_codes", [])]
        if not candidate_models or not candidate_type_codes:
            raise ValidationError("invalid_candidate_device", "Candidate devices require candidate_models and candidate_type_codes")
        topology = self._get_topology_snapshot()
        self.validator.ensure_device_name_available(device_name, topology)
        result = self._queue_operation(
            "add_candidate_device",
            {
                "device_name": device_name,
                "x": x,
                "y": y,
                "candidate_models": candidate_models,
                "candidate_type_codes": candidate_type_codes,
            },
            timeout_seconds=120.0,
        )
        return ok("Candidate device added", data=result, connected=True, bridge=self._bridge_metadata())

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

    def _connect_candidate_devices(self, arguments: dict[str, Any]) -> dict[str, Any]:
        topology = self._get_topology_snapshot()
        left_device_name = self.validator.validate_device_name(str(arguments["left_device"]))
        right_device_name = self.validator.validate_device_name(str(arguments["right_device"]))
        self.validator.ensure_device_name_present_once(left_device_name, topology)
        self.validator.ensure_device_name_present_once(right_device_name, topology)
        left_port = str(arguments["left_port"]).strip()
        right_port = str(arguments["right_port"]).strip()
        if not left_port or not right_port:
            raise ValidationError("invalid_candidate_link_port", "Candidate-device links require explicit non-empty port names")
        cable_type = self.validator.validate_cable(str(arguments["cable_type"]))
        result = self._queue_operation(
            "connect_devices",
            {
                "left_device": left_device_name,
                "left_port": left_port,
                "left_supports_cli": False,
                "right_device": right_device_name,
                "right_port": right_port,
                "right_supports_cli": False,
                "cable_type": cable_type,
                "auto_activate": bool(arguments.get("auto_activate", False)),
            },
            timeout_seconds=120.0,
        )
        return ok("Candidate devices connected", data=result, connected=True, bridge=self._bridge_metadata())

    def _configure_iot_server(self, arguments: dict[str, Any]) -> dict[str, Any]:
        device_name = self.validator.validate_device_name(str(arguments["device_name"]))
        model = self.validator.resolve_model(str(arguments.get("device_model") or "Server-PT"))
        topology = self._get_topology_snapshot()
        existing_device = None
        try:
            existing_device = self.validator.ensure_device_name_present_once(device_name, topology)
        except ValidationError as exc:
            if exc.code != "device_not_found":
                raise
        create_result = None
        if existing_device is None:
            if not bool(arguments.get("create_if_missing", True)):
                raise ValidationError("device_not_found", f"Device not found: {device_name}", {"device_name": device_name})
            if "x" not in arguments or "y" not in arguments:
                raise ValidationError("missing_coordinates", "Creating an IoT server requires x and y coordinates")
            create_result = self._add_device(
                {
                    "device_model": model,
                    "device_name": device_name,
                    "x": arguments["x"],
                    "y": arguments["y"],
                }
            )
        ip_payload = self._build_endpoint_ip_payload(arguments, default_port="FastEthernet0")
        addressing_result = None
        if ip_payload is not None:
            addressing_result = self._queue_operation("configure_endpoint_ip", ip_payload, timeout_seconds=120.0)
        server_spec = {
            "device_name": device_name,
            "device_service_name": str(arguments.get("device_service_name") or device_name).strip(),
            "registration_server": str(arguments.get("registration_server") or "").strip(),
            "registration_ip": str(arguments.get("registration_ip") or "").strip(),
            "account": {
                "username": str(arguments.get("account_username") or "").strip(),
                "password": str(arguments.get("account_password") or "").strip(),
            },
        }
        if server_spec["registration_ip"]:
            server_spec["registration_ip"] = validate_ipv4(server_spec["registration_ip"], "registration_ip")
        server_result = self._queue_operation("configure_iot_server", server_spec, timeout_seconds=180.0)
        return ok(
            "IoT server configured",
            data={
                "create_result": create_result,
                "addressing_result": addressing_result,
                "iot_server_result": server_result,
            },
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _configure_iot_device(self, arguments: dict[str, Any]) -> dict[str, Any]:
        device_name = self.validator.validate_device_name(str(arguments["device_name"]))
        topology = self._get_topology_snapshot()
        self.validator.ensure_device_name_present_once(device_name, topology)
        ip_payload = self._build_endpoint_ip_payload(arguments, default_port=str(arguments.get("interface_name") or "Wireless0"))
        addressing_result = None
        if ip_payload is not None:
            addressing_result = self._queue_operation("configure_endpoint_ip", ip_payload, timeout_seconds=120.0)
        registration_ip = str(arguments.get("registration_ip") or "").strip()
        registration_server = str(arguments.get("registration_server") or "").strip()
        iot_result = self._queue_operation(
            "configure_iot_device",
            {
                "device_name": device_name,
                "interface_name": str(arguments.get("interface_name") or "Wireless0").strip(),
                "preferred_ssid": str(arguments.get("preferred_ssid") or "").strip(),
                "wireless_password": str(arguments.get("wireless_password") or "").strip(),
                "registration_mode": str(arguments.get("registration_mode") or "remote_server").strip().lower(),
                "registration_server": registration_server,
                "registration_ip": validate_ipv4(registration_ip, "registration_ip") if registration_ip else None,
                "registration_username": str(arguments.get("registration_username") or "").strip(),
                "registration_password": str(arguments.get("registration_password") or "").strip(),
            },
            timeout_seconds=180.0,
        )
        return ok(
            "IoT device configured",
            data={
                "addressing_result": addressing_result,
                "iot_device_result": iot_result,
            },
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _build_endpoint_ip_payload(self, arguments: dict[str, Any], *, default_port: str) -> dict[str, Any] | None:
        dhcp_provided = "dhcp" in arguments
        static_provided = any(key in arguments for key in ["ip_address", "subnet_mask", "default_gateway", "dns_server"])
        if not dhcp_provided and not static_provided:
            return None
        payload: dict[str, Any] = {
            "device_name": self.validator.validate_device_name(str(arguments["device_name"])),
            "port": str(arguments.get("interface_name") or arguments.get("port") or default_port).strip(),
            "dhcp": bool(arguments.get("dhcp", False)),
            "ip_address": None,
            "subnet_mask": None,
            "default_gateway": None,
            "dns_server": None,
        }
        if payload["dhcp"]:
            if static_provided:
                raise ValidationError("invalid_endpoint_config", "DHCP mode cannot be combined with static IP fields")
            return payload
        if "ip_address" not in arguments or "subnet_mask" not in arguments:
            raise ValidationError("invalid_endpoint_config", "Static mode requires ip_address and subnet_mask")
        payload["ip_address"] = validate_ipv4(str(arguments["ip_address"]), "ip_address")
        payload["subnet_mask"] = validate_subnet_mask(str(arguments["subnet_mask"]))
        if arguments.get("default_gateway"):
            payload["default_gateway"] = validate_ipv4(str(arguments["default_gateway"]), "default_gateway")
        if arguments.get("dns_server"):
            payload["dns_server"] = validate_ipv4(str(arguments["dns_server"]), "dns_server")
        return payload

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
        destination_device = arguments.get("destination_device")
        destination_port = str(arguments.get("destination_port") or "")
        destination_ip_raw = arguments.get("destination_ip")
        if destination_device is None and destination_ip_raw is None:
            raise ValidationError("invalid_ping_target", "Ping requires destination_device or destination_ip")
        destination_device_name = None
        if destination_device is not None:
            destination_device_name = self.validator.validate_device_name(str(destination_device))
        destination_ip = None
        if destination_ip_raw is not None:
            destination_ip = validate_ipv4(str(destination_ip_raw), "destination_ip")
        count = int(arguments.get("count", 4))
        timeout_ms = int(arguments.get("timeout_ms", 1000))
        wait_ms = int(arguments.get("wait_ms", 250))
        result = self._queue_operation(
            "ping",
            {
                "source_device": source_device,
                "source_port": source_port,
                "destination_device": destination_device_name,
                "destination_port": destination_port,
                "destination_ip": destination_ip,
                "count": count,
                "timeout_ms": timeout_ms,
                "wait_ms": wait_ms,
            },
            timeout_seconds=max(30.0, (count * (timeout_ms + wait_ms)) / 1000.0 + 5.0),
        )
        return ok(
            "Ping completed",
            data=result,
            connected=True,
            bridge=self._bridge_metadata(),
            source_device=source_device,
            destination_device=destination_device_name,
            destination_ip=destination_ip,
        )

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
        module_profile = self._resolve_module_profile(model, arguments)
        result = self._queue_operation(
            "prepare_device_modules",
            {
                "device_name": device_name,
                "device_model": model,
                "physical_modules": module_profile["physical_modules"],
            },
            timeout_seconds=120.0,
        )
        return ok(
            "Device modules prepared",
            data={
                **result,
                "module_plan": module_profile["physical_modules"],
                "selected_module_ids": module_profile["selected_module_ids"],
                "primary_port": module_profile["primary_port"],
                "effective_ports": module_profile["port_names"],
            },
            connected=True,
            bridge=self._bridge_metadata(),
        )

    def _plan_device_modules(self, arguments: dict[str, Any]) -> dict[str, Any]:
        model = self.validator.resolve_model(str(arguments["device_model"]))
        module_profile = self._resolve_module_profile(model, arguments)
        return ok(
            "Device modules planned",
            data={
                "device_model": model,
                "module_plan": module_profile["physical_modules"],
                "selected_module_ids": module_profile["selected_module_ids"],
                "selection_mode": module_profile["selection_mode"],
                "primary_port": module_profile["primary_port"],
                "effective_ports": module_profile["port_names"],
            },
            connected=self.bridge_state.status()["connected"],
            bridge=self._bridge_metadata(),
        )

    def _resolve_module_profile(self, model: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return plan_device_modules(
            device={
                "model": model,
                "physical_modules": arguments.get("physical_modules"),
                "module_requirements": arguments.get("module_requirements"),
                "available_module_ids": arguments.get("available_module_ids"),
            },
            resolved_model=model,
            incident_links=[],
            validator=self.validator,
        )

    def _export_topology(self, _: dict[str, Any]) -> dict[str, Any]:
        topology = self._get_topology({})
        return ok("Topology exported", data=topology["data"], connected=True, bridge=self._bridge_metadata())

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

    def _parse_vlan_spec(self, item: dict[str, Any]) -> VLANSpec:
        vlan_id = int(item["vlan_id"])
        if vlan_id < 1 or vlan_id > 4094:
            raise ValidationError("invalid_vlan_id", f"Invalid VLAN ID: {vlan_id}")
        return VLANSpec(
            vlan_id=vlan_id,
            name=str(item["name"]).strip(),
            network=str(item["network"]).strip(),
            subnet_mask=validate_subnet_mask(str(item["subnet_mask"])),
            gateway=validate_ipv4(str(item["gateway"]), "gateway"),
        )

    def _parse_access_port_spec(self, item: dict[str, Any]) -> AccessPortSpec:
        return AccessPortSpec(
            interface_name=str(item["interface_name"]).strip(),
            vlan_id=int(item["vlan_id"]),
            description=str(item.get("description", "")).strip(),
        )

    def _parse_trunk_port_spec(self, item: dict[str, Any]) -> TrunkPortSpec:
        return TrunkPortSpec(
            interface_name=str(item["interface_name"]).strip(),
            allowed_vlans=[int(value) for value in item["allowed_vlans"]],
            native_vlan=int(item["native_vlan"]) if item.get("native_vlan") is not None else None,
            description=str(item.get("description", "")).strip(),
        )

    def _parse_subinterface_spec(self, item: dict[str, Any]) -> RouterSubinterfaceSpec:
        return RouterSubinterfaceSpec(
            parent_interface=str(item["parent_interface"]).strip(),
            vlan_id=int(item["vlan_id"]),
            ip_address=validate_ipv4(str(item["ip_address"]), "ip_address"),
            subnet_mask=validate_subnet_mask(str(item["subnet_mask"])),
            description=str(item.get("description", "")).strip(),
            native_vlan=bool(item.get("native_vlan", False)),
        )

    def _parse_dhcp_pool_spec(self, item: dict[str, Any]) -> DHCPPoolSpec:
        excluded_ranges = []
        for entry in item.get("excluded_ranges", []):
            start_ip = validate_ipv4(str(entry["start"]), "excluded_start")
            end_ip = validate_ipv4(str(entry.get("end", entry["start"])), "excluded_end")
            excluded_ranges.append((start_ip, end_ip))
        return DHCPPoolSpec(
            name=str(item["name"]).strip(),
            network=str(item["network"]).strip(),
            subnet_mask=validate_subnet_mask(str(item["subnet_mask"])),
            default_router=validate_ipv4(str(item["default_router"]), "default_router"),
            dns_server=validate_ipv4(str(item["dns_server"]), "dns_server"),
            domain_name=str(item["domain_name"]).strip() if item.get("domain_name") else None,
            excluded_ranges=excluded_ranges,
        )

    def _parse_acl_spec(self, item: dict[str, Any]) -> ACLSpec:
        rules = [
            ACLRuleSpec(
                action=str(rule["action"]).strip(),
                protocol=str(rule.get("protocol", "ip")).strip(),
                source=str(rule.get("source", "any")).strip(),
                source_wildcard=str(rule["source_wildcard"]).strip() if rule.get("source_wildcard") else None,
                source_operator=str(rule["source_operator"]).strip() if rule.get("source_operator") else None,
                source_port=str(rule["source_port"]).strip() if rule.get("source_port") else None,
                destination=str(rule.get("destination", "any")).strip(),
                destination_wildcard=str(rule["destination_wildcard"]).strip() if rule.get("destination_wildcard") else None,
                destination_operator=str(rule["destination_operator"]).strip() if rule.get("destination_operator") else None,
                destination_port=str(rule["destination_port"]).strip() if rule.get("destination_port") else None,
                remark=str(rule["remark"]).strip() if rule.get("remark") else None,
            )
            for rule in item["rules"]
        ]
        applications = [
            ACLApplicationSpec(interface_name=str(app["interface_name"]).strip(), direction=str(app["direction"]).strip())
            for app in item.get("applications", [])
        ]
        return ACLSpec(
            name=str(item["name"]).strip(),
            acl_type=str(item["acl_type"]).strip(),
            rules=rules,
            applications=applications,
        )


def tool_result_content(payload: dict[str, Any], is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=True)}],
        "structuredContent": payload,
        "isError": is_error,
    }
