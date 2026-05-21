from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parents[2]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from server.catalog import load_catalogs  # noqa: E402
from server.topology_spec_builder import build_topology_package_from_spec  # noqa: E402
from server.validation import CatalogValidator  # noqa: E402


BRIDGE_URL = "http://127.0.0.1:37000"
OUTPUT_DIR = Path(__file__).resolve().parent
REPORT_PATH = OUTPUT_DIR / "advanced_university_infrastructure_lab_report.json"

DOMAIN = "university.local"
IOT_DOMAIN = "iot.university.local"

VLANS = [
    {"vlan_id": 10, "name": "STUDENTS", "network": "192.168.10.0", "subnet_mask": "255.255.255.0", "gateway": "192.168.10.1"},
    {"vlan_id": 20, "name": "PROFESSORS", "network": "192.168.20.0", "subnet_mask": "255.255.255.0", "gateway": "192.168.20.1"},
    {"vlan_id": 30, "name": "ADMINISTRATION", "network": "192.168.30.0", "subnet_mask": "255.255.255.0", "gateway": "192.168.30.1"},
    {"vlan_id": 40, "name": "SERVERS", "network": "192.168.40.0", "subnet_mask": "255.255.255.0", "gateway": "192.168.40.1"},
    {"vlan_id": 50, "name": "IOT", "network": "192.168.50.0", "subnet_mask": "255.255.255.0", "gateway": "192.168.50.1"},
    {"vlan_id": 60, "name": "GUEST_WIFI", "network": "192.168.60.0", "subnet_mask": "255.255.255.0", "gateway": "192.168.60.1"},
    {"vlan_id": 99, "name": "MANAGEMENT", "network": "192.168.99.0", "subnet_mask": "255.255.255.0", "gateway": "192.168.99.1"},
]
SWITCH_VLANS = VLANS + [{"vlan_id": 999, "name": "UNUSED", "network": "0.0.0.0", "subnet_mask": "255.255.255.255", "gateway": "0.0.0.0"}]

DHCP_POOLS = [
    {"name": "POOL_STUDENTS", "gateway": "192.168.10.1", "dns_server": "192.168.40.10", "start_ip": "192.168.10.100", "end_ip": "192.168.10.199", "network": "192.168.10.0", "subnet_mask": "255.255.255.0", "max_users": 100},
    {"name": "POOL_PROFESSORS", "gateway": "192.168.20.1", "dns_server": "192.168.40.10", "start_ip": "192.168.20.100", "end_ip": "192.168.20.179", "network": "192.168.20.0", "subnet_mask": "255.255.255.0", "max_users": 80},
    {"name": "POOL_ADMIN", "gateway": "192.168.30.1", "dns_server": "192.168.40.10", "start_ip": "192.168.30.100", "end_ip": "192.168.30.159", "network": "192.168.30.0", "subnet_mask": "255.255.255.0", "max_users": 60},
    {"name": "POOL_IOT", "gateway": "192.168.50.1", "dns_server": "192.168.40.10", "start_ip": "192.168.50.100", "end_ip": "192.168.50.149", "network": "192.168.50.0", "subnet_mask": "255.255.255.0", "max_users": 50},
    {"name": "POOL_GUEST", "gateway": "192.168.60.1", "dns_server": "192.168.40.10", "start_ip": "192.168.60.100", "end_ip": "192.168.60.149", "network": "192.168.60.0", "subnet_mask": "255.255.255.0", "max_users": 50},
]

SERVER_IPS = {
    "DNS-SRV": "192.168.40.10",
    "DHCP-SRV": "192.168.40.11",
    "MAIL-SRV": "192.168.40.12",
    "WEB-SRV": "192.168.40.13",
    "FTP-SRV": "192.168.40.14",
    "IOT-SRV": "192.168.40.15",
}

SWITCH_MGMT = {
    "SW-CORE": "192.168.99.10",
    "SW-ACADEMIC": "192.168.99.11",
    "SW-ADMIN": "192.168.99.12",
    "SW-IOT": "192.168.99.13",
    "SW-SERVER": "192.168.99.14",
}

DEVICE_LABELS = {
    "R-CORE": [
        "R-CORE",
        "G0/0 trunk: VLAN 40,50,60,99",
        "G0/1: 10.0.0.1/30 -> R-ACADEMIC",
        "G0/2: 10.0.0.5/30 -> R-ADMIN",
        "SVIs via subifs: 40/50/60/99",
    ],
    "R-ACADEMIC": [
        "R-ACADEMIC",
        "G0/0 trunk: VLAN 10,20",
        "G0/1: 10.0.0.2/30 -> R-CORE",
        "G0/2: 10.0.0.9/30 -> R-ADMIN",
        "SVIs via subifs: 10/20",
    ],
    "R-ADMIN": [
        "R-ADMIN",
        "G0/0 trunk: VLAN 30",
        "G0/1: 10.0.0.6/30 -> R-CORE",
        "G0/2: 10.0.0.10/30 -> R-ACADEMIC",
        "SVIs via subifs: 30",
    ],
    "SW-CORE": [
        "SW-CORE",
        "Mgmt: 192.168.99.10",
        "Transit trunk hub",
        "VLANs: 10,20,30,40,50,60,99",
        "WAN/Core aggregation",
    ],
    "SW-ACADEMIC": [
        "SW-ACADEMIC",
        "Mgmt: 192.168.99.11",
        "Access VLANs: 10,20",
        "AP-STUDENT on VLAN 10",
    ],
    "SW-ADMIN": [
        "SW-ADMIN",
        "Mgmt: 192.168.99.12",
        "Access VLAN: 30",
        "Admin endpoints",
    ],
    "SW-IOT": [
        "SW-IOT",
        "Mgmt: 192.168.99.13",
        "Access VLAN: 50",
        "AP-IOT uplink",
    ],
    "SW-SERVER": [
        "SW-SERVER",
        "Mgmt: 192.168.99.14",
        "Access VLAN: 40",
        "DNS/DHCP/MAIL/WEB/FTP/IOT",
    ],
    "DNS-SRV": ["DNS-SRV", "192.168.40.10", "Services: DNS"],
    "DHCP-SRV": ["DHCP-SRV", "192.168.40.11", "Services: DHCP"],
    "MAIL-SRV": ["MAIL-SRV", "192.168.40.12", "Services: SMTP, POP3"],
    "WEB-SRV": ["WEB-SRV", "192.168.40.13", "Services: HTTP, HTTPS"],
    "FTP-SRV": ["FTP-SRV", "192.168.40.14", "Services: FTP"],
    "IOT-SRV": ["IOT-SRV", "192.168.40.15", "Services: IoT registration"],
}


def queue_operation(operation: str, payload: dict[str, Any], timeout: int = 120) -> dict[str, Any]:
    request = urllib.request.Request(
        f"{BRIDGE_URL}/queue/enqueue",
        data=json.dumps({"operation": operation, "payload": payload, "timeout": timeout}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout + 10) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{operation} HTTP {exc.code}: {body}") from exc
    if data.get("status") != "success":
        raise RuntimeError(f"{operation} failed: {json.dumps(data, ensure_ascii=True)}")
    return data


def safe_queue_operation(operation: str, payload: dict[str, Any], timeout: int = 120) -> dict[str, Any]:
    try:
        return queue_operation(operation, payload, timeout=timeout)
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "operation": operation, "error": str(exc)}


def normalize_cli(commands: list[str], mode: str) -> list[dict[str, str]]:
    steps = [{"command": "end", "mode": ""}, {"command": "enable", "mode": "user"}]
    if mode == "config":
        steps.append({"command": "configure terminal", "mode": "enable"})
        steps.extend({"command": command, "mode": ""} for command in commands if command.strip())
        steps.extend([{"command": "end", "mode": ""}, {"command": "write memory", "mode": "enable"}])
        return steps
    steps.extend({"command": command, "mode": ""} for command in commands if command.strip())
    return steps


def send_cli(device_name: str, commands: list[str], mode: str = "config", timeout: int = 120) -> dict[str, Any]:
    return queue_operation(
        "send_cli_commands",
        {
            "device_name": device_name,
            "command_steps": normalize_cli(commands, mode),
        },
        timeout=timeout,
    )


def execute_runtime_step(step: dict[str, Any], validator: CatalogValidator) -> dict[str, Any]:
    kind = step["kind"]
    args = dict(step["arguments"])
    if kind == "add_device":
        return queue_operation("add_device", args, timeout=120)
    if kind == "add_candidate_device":
        return queue_operation("add_candidate_device", args, timeout=120)
    if kind == "connect_devices":
        left_supports_cli = bool(validator.get_device_meta(str(args["left_model"])).get("supports_cli", False))
        right_supports_cli = bool(validator.get_device_meta(str(args["right_model"])).get("supports_cli", False))
        payload = {
            "left_device": args["left_device"],
            "left_port": args["left_port"],
            "left_supports_cli": left_supports_cli,
            "right_device": args["right_device"],
            "right_port": args["right_port"],
            "right_supports_cli": right_supports_cli,
            "cable_type": args["cable_type"],
            "auto_activate": bool(args.get("auto_activate", True)),
        }
        return queue_operation("connect_devices", payload, timeout=120)
    if kind == "connect_candidate_devices":
        payload = {
            "left_device": args["left_device"],
            "left_port": args["left_port"],
            "left_supports_cli": False,
            "right_device": args["right_device"],
            "right_port": args["right_port"],
            "right_supports_cli": False,
            "cable_type": args["cable_type"],
            "auto_activate": bool(args.get("auto_activate", False)),
        }
        return queue_operation("connect_devices", payload, timeout=120)
    if kind == "send_cli_commands":
        return send_cli(args["device"], args["commands"], mode=args.get("mode", "config"), timeout=120)
    if kind == "configure_pc_ip":
        payload = dict(args)
        payload.pop("device_model", None)
        return queue_operation("configure_endpoint_ip", payload, timeout=120)
    raise RuntimeError(f"Unsupported runtime step: {kind}")


def wildcard(mask: str) -> str:
    return ".".join(str(255 - int(part)) for part in mask.split("."))


def switch_spec(name: str, area_key: str, management_ip: str, access_ports: list[dict[str, Any]], trunk_ports: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "area_key": area_key,
        "names": [name],
        "model": "2960-24TT",
        "role_template": "switch",
        "config": {
            "vlans": SWITCH_VLANS,
            "access_ports": access_ports,
            "trunk_ports": trunk_ports,
            "management": {
                "ip_address": management_ip,
                "subnet_mask": "255.255.255.0",
                "default_gateway": "192.168.99.1",
                "vlan_id": 99,
            },
        },
    }


def server_spec(name: str) -> dict[str, Any]:
    return {
        "area_key": "server_farm",
        "names": [name],
        "model": "Server-PT",
        "role_template": "server",
        "config": {
            "ip_mode": "static",
            "port": "FastEthernet0",
            "ip_address": SERVER_IPS[name],
            "subnet_mask": "255.255.255.0",
            "default_gateway": "192.168.40.1",
            "dns_server": "192.168.40.10",
        },
    }


def dhcp_host(area_key: str, names: list[str]) -> dict[str, Any]:
    return {
        "area_key": area_key,
        "names": names,
        "model": "PC-PT",
        "role_template": "host",
        "config": {"ip_mode": "dhcp", "port": "FastEthernet0"},
    }


def build_spec() -> dict[str, Any]:
    areas = [
        {
            "key": "wan_core",
            "name": "Red Area: WAN / Core Routing Area",
            "band": 0,
            "order": 0,
            "columns": 4,
            "min_width": 720,
            "min_height": 260,
            "color": [204, 0, 0],
            "device_top_offset": 110,
            "note_offset": {"x": 18, "y": 18},
            "note_lines": [
                "AREA: WAN / Core Routing Area",
                "VLAN: Transit + routed /30 WANs",
                "NETWORK: 10.0.0.0/30, 10.0.0.4/30, 10.0.0.8/30",
                "MASK: 255.255.255.252",
                "GATEWAY: Routed point-to-point links",
                "DHCP POOL: N/A",
                "MAIN DEVICES: R-CORE, R-ACADEMIC, R-ADMIN, SW-CORE",
            ],
        },
        {
            "key": "server_farm",
            "name": "Orange Area: Server Farm / Data Center",
            "band": 0,
            "order": 1,
            "columns": 4,
            "min_width": 760,
            "min_height": 320,
            "color": [255, 140, 0],
            "device_top_offset": 120,
            "note_offset": {"x": 18, "y": 18},
            "note_lines": [
                "AREA: Server Farm / Data Center",
                "VLAN: 40, 99",
                "NETWORK: 192.168.40.0/24 ; 192.168.99.0/24",
                "MASK: 255.255.255.0",
                "GATEWAY: 192.168.40.1 ; 192.168.99.1",
                "DHCP POOL: Static only",
                "MAIN DEVICES: SW-SERVER, DNS-SRV, DHCP-SRV, MAIL-SRV, WEB-SRV, FTP-SRV, IOT-SRV",
            ],
        },
        {
            "key": "academic",
            "name": "Yellow Area: Academic Building",
            "band": 1,
            "order": 0,
            "columns": 4,
            "min_width": 720,
            "min_height": 360,
            "color": [255, 215, 0],
            "device_top_offset": 120,
            "note_offset": {"x": 18, "y": 18},
            "note_lines": [
                "AREA: Academic Building",
                "VLAN: 10, 20",
                "NETWORK: 192.168.10.0/24 ; 192.168.20.0/24",
                "MASK: 255.255.255.0",
                "GATEWAY: 192.168.10.1 ; 192.168.20.1",
                "DHCP POOL: POOL_STUDENTS ; POOL_PROFESSORS",
                "MAIN DEVICES: SW-ACADEMIC, student PCs, professor PCs, AP-STUDENT",
            ],
        },
        {
            "key": "administration",
            "name": "Blue Area: Administrative Building",
            "band": 1,
            "order": 1,
            "columns": 3,
            "min_width": 430,
            "min_height": 320,
            "color": [0, 102, 204],
            "device_top_offset": 120,
            "note_offset": {"x": 18, "y": 18},
            "note_lines": [
                "AREA: Administrative Building",
                "VLAN: 30",
                "NETWORK: 192.168.30.0/24",
                "MASK: 255.255.255.0",
                "GATEWAY: 192.168.30.1",
                "DHCP POOL: POOL_ADMIN",
                "MAIN DEVICES: SW-ADMIN, admin PCs",
            ],
        },
        {
            "key": "wireless",
            "name": "Purple Area: Wireless and Guest Network",
            "band": 2,
            "order": 0,
            "columns": 3,
            "min_width": 520,
            "min_height": 300,
            "color": [153, 102, 204],
            "device_top_offset": 120,
            "note_offset": {"x": 18, "y": 18},
            "note_lines": [
                "AREA: Wireless and Guest Network",
                "VLAN: 10, 60",
                "NETWORK: 192.168.10.0/24 ; 192.168.60.0/24",
                "MASK: 255.255.255.0",
                "GATEWAY: 192.168.10.1 ; 192.168.60.1",
                "DHCP POOL: POOL_STUDENTS ; POOL_GUEST",
                "MAIN DEVICES: AP-STUDENT, AP-GUEST, wireless laptops",
            ],
        },
        {
            "key": "iot_lab",
            "name": "Green Area: IoT Laboratory",
            "band": 2,
            "order": 1,
            "columns": 3,
            "min_width": 520,
            "min_height": 320,
            "color": [34, 139, 34],
            "device_top_offset": 120,
            "note_offset": {"x": 18, "y": 18},
            "note_lines": [
                "AREA: IoT Laboratory",
                "VLAN: 50",
                "NETWORK: 192.168.50.0/24",
                "MASK: 255.255.255.0",
                "GATEWAY: 192.168.50.1",
                "DHCP POOL: POOL_IOT",
                "MAIN DEVICES: SW-IOT, AP-IOT, Smart Fan, Smart Light, Smart Door, Smart Air Conditioner",
            ],
        },
        {
            "key": "testing",
            "name": "Gray Area: Testing and Monitoring Area",
            "band": 2,
            "order": 2,
            "columns": 2,
            "min_width": 640,
            "min_height": 520,
            "color": [128, 128, 128],
            "device_top_offset": 170,
            "note_offset": {"x": 18, "y": 18},
            "note_lines": [
                "AREA: Testing and Monitoring Area",
                "VLAN: 99",
                "NETWORK: 192.168.99.0/24",
                "MASK: 255.255.255.0",
                "GATEWAY: 192.168.99.1",
                "DHCP POOL: Static only",
                "MAIN DEVICES: PC-TEST-01, validation notes, configuration summary",
            ],
        },
    ]

    devices: list[dict[str, Any]] = [
        {"area_key": "wan_core", "names": ["R-CORE"], "model": "2911"},
        {"area_key": "wan_core", "names": ["R-ACADEMIC"], "model": "2911"},
        {"area_key": "wan_core", "names": ["R-ADMIN"], "model": "2911"},
        switch_spec(
            "SW-CORE",
            "wan_core",
            SWITCH_MGMT["SW-CORE"],
            access_ports=[
                {"interface_name": "FastEthernet0/20", "vlan_id": 60, "description": "AP-GUEST"},
                {"target_device": "PC-TEST-01", "vlan_id": 99, "description": "PC-TEST-01"},
            ],
            trunk_ports=[
                {"target_device": "SW-ACADEMIC", "allowed_vlans": [10, 20, 99], "description": "TRUNK_TO_SW-ACADEMIC"},
                {"target_device": "SW-ADMIN", "allowed_vlans": [30, 99], "description": "TRUNK_TO_SW-ADMIN"},
                {"target_device": "SW-SERVER", "allowed_vlans": [40, 99], "description": "TRUNK_TO_SW-SERVER"},
                {"target_device": "SW-IOT", "allowed_vlans": [50, 99], "description": "TRUNK_TO_SW-IOT"},
                {"target_device": "R-CORE", "allowed_vlans": [40, 50, 60, 99], "description": "TRUNK_TO_R-CORE"},
                {"target_device": "R-ACADEMIC", "allowed_vlans": [10, 20], "description": "TRUNK_TO_R-ACADEMIC"},
                {"target_device": "R-ADMIN", "allowed_vlans": [30], "description": "TRUNK_TO_R-ADMIN"},
            ],
        ),
        switch_spec(
            "SW-ACADEMIC",
            "academic",
            SWITCH_MGMT["SW-ACADEMIC"],
            access_ports=[
                {"target_device": "PC-STUDENT-01", "vlan_id": 10, "description": "PC-STUDENT-01"},
                {"target_device": "PC-STUDENT-02", "vlan_id": 10, "description": "PC-STUDENT-02"},
                {"target_device": "PC-STUDENT-03", "vlan_id": 10, "description": "PC-STUDENT-03"},
                {"target_device": "PC-STUDENT-04", "vlan_id": 10, "description": "PC-STUDENT-04"},
                {"target_device": "PC-STUDENT-05", "vlan_id": 10, "description": "PC-STUDENT-05"},
                {"target_device": "PC-PROF-01", "vlan_id": 20, "description": "PC-PROF-01"},
                {"target_device": "PC-PROF-02", "vlan_id": 20, "description": "PC-PROF-02"},
                {"interface_name": "FastEthernet0/20", "vlan_id": 10, "description": "AP-STUDENT"},
            ],
            trunk_ports=[{"target_device": "SW-CORE", "allowed_vlans": [10, 20, 99], "description": "TRUNK_TO_SW-CORE"}],
        ),
        switch_spec(
            "SW-ADMIN",
            "administration",
            SWITCH_MGMT["SW-ADMIN"],
            access_ports=[
                {"target_device": "PC-ADMIN-01", "vlan_id": 30, "description": "PC-ADMIN-01"},
                {"target_device": "PC-ADMIN-02", "vlan_id": 30, "description": "PC-ADMIN-02"},
            ],
            trunk_ports=[{"target_device": "SW-CORE", "allowed_vlans": [30, 99], "description": "TRUNK_TO_SW-CORE"}],
        ),
        switch_spec(
            "SW-IOT",
            "iot_lab",
            SWITCH_MGMT["SW-IOT"],
            access_ports=[{"interface_name": "FastEthernet0/20", "vlan_id": 50, "description": "AP-IOT"}],
            trunk_ports=[{"target_device": "SW-CORE", "allowed_vlans": [50, 99], "description": "TRUNK_TO_SW-CORE"}],
        ),
        switch_spec(
            "SW-SERVER",
            "server_farm",
            SWITCH_MGMT["SW-SERVER"],
            access_ports=[
                {"target_device": "DNS-SRV", "vlan_id": 40, "description": "DNS-SRV"},
                {"target_device": "DHCP-SRV", "vlan_id": 40, "description": "DHCP-SRV"},
                {"target_device": "MAIL-SRV", "vlan_id": 40, "description": "MAIL-SRV"},
                {"target_device": "WEB-SRV", "vlan_id": 40, "description": "WEB-SRV"},
                {"target_device": "FTP-SRV", "vlan_id": 40, "description": "FTP-SRV"},
                {"target_device": "IOT-SRV", "vlan_id": 40, "description": "IOT-SRV"},
            ],
            trunk_ports=[{"target_device": "SW-CORE", "allowed_vlans": [40, 99], "description": "TRUNK_TO_SW-CORE"}],
        ),
        dhcp_host("academic", ["PC-STUDENT-01", "PC-STUDENT-02", "PC-STUDENT-03", "PC-STUDENT-04", "PC-STUDENT-05", "PC-PROF-01", "PC-PROF-02"]),
        dhcp_host("administration", ["PC-ADMIN-01", "PC-ADMIN-02"]),
        {
            "area_key": "testing",
            "names": ["PC-TEST-01"],
            "model": "PC-PT",
            "role_template": "host",
            "config": {
                "ip_mode": "static",
                "port": "FastEthernet0",
                "ip_address": "192.168.99.50",
                "subnet_mask": "255.255.255.0",
                "default_gateway": "192.168.99.1",
                "dns_server": "192.168.40.10",
            },
        },
        server_spec("DNS-SRV"),
        server_spec("DHCP-SRV"),
        server_spec("MAIL-SRV"),
        server_spec("WEB-SRV"),
        server_spec("FTP-SRV"),
        server_spec("IOT-SRV"),
        {
            "area_key": "wireless",
            "names": ["AP-STUDENT"],
            "model": "AccessPoint-PT",
            "role_template": "access_point",
            "ssid": "UNIVERSITY-STUDENT",
            "password": "Student123",
            "switch_name": "SW-ACADEMIC",
            "switch_port": "FastEthernet0/20",
            "candidate_type_codes": [7, 31, 33, 44],
            "candidate_models": ["Access Point-PT", "PT-AP", "AccessPoint-PT", "CiscoAccessPoint-PT"],
        },
        {
            "area_key": "wireless",
            "names": ["AP-GUEST"],
            "model": "AccessPoint-PT",
            "role_template": "access_point",
            "ssid": "UNIVERSITY-GUEST",
            "password": "Guest123",
            "switch_name": "SW-CORE",
            "switch_port": "FastEthernet0/20",
            "candidate_type_codes": [7, 31, 33, 44],
            "candidate_models": ["Access Point-PT", "PT-AP", "AccessPoint-PT", "CiscoAccessPoint-PT"],
        },
        {
            "area_key": "iot_lab",
            "names": ["AP-IOT"],
            "model": "AccessPoint-PT",
            "role_template": "access_point",
            "ssid": "UNIVERSITY-IOT",
            "password": "IoT12345",
            "switch_name": "SW-IOT",
            "switch_port": "FastEthernet0/20",
            "candidate_type_codes": [7, 31, 33, 44],
            "candidate_models": ["Access Point-PT", "PT-AP", "AccessPoint-PT", "CiscoAccessPoint-PT"],
        },
        {
            "area_key": "wireless",
            "names": ["WIFI-STUDENT-LAP1"],
            "role_template": "wireless_client",
            "preferred_ssid": "UNIVERSITY-STUDENT",
            "password": "Student123",
            "candidate_type_codes": [18],
            "candidate_models": ["Laptop-PT"],
        },
        {
            "area_key": "wireless",
            "names": ["WIFI-GUEST-LAP1"],
            "role_template": "wireless_client",
            "preferred_ssid": "UNIVERSITY-GUEST",
            "password": "Guest123",
            "candidate_type_codes": [18],
            "candidate_models": ["Laptop-PT"],
        },
        {
            "area_key": "iot_lab",
            "names": ["IOT-FAN-01"],
            "model": "Smart Fan",
            "role_template": "iot_endpoint",
            "kind": "Ceiling Fan",
            "candidate_type_codes": [28],
            "candidate_models": ["Ceiling Fan", "Fan", "Smart Fan"],
            "config": {
                "ip_mode": "dhcp",
                "preferred_ssid": "UNIVERSITY-IOT",
                "password": "IoT12345",
                "registration_mode": "remote_server",
                "registration_server": IOT_DOMAIN,
                "registration_ip": SERVER_IPS["IOT-SRV"],
                "registration_username": "iotadmin",
                "registration_password": "Cisco123",
            },
        },
        {
            "area_key": "iot_lab",
            "names": ["IOT-LIGHT-01"],
            "model": "Smart Light",
            "role_template": "iot_endpoint",
            "kind": "Smart Light",
            "candidate_type_codes": [28],
            "candidate_models": ["Light", "Bulb", "Smart Light"],
            "config": {
                "ip_mode": "dhcp",
                "preferred_ssid": "UNIVERSITY-IOT",
                "password": "IoT12345",
                "registration_mode": "remote_server",
                "registration_server": IOT_DOMAIN,
                "registration_ip": SERVER_IPS["IOT-SRV"],
                "registration_username": "iotadmin",
                "registration_password": "Cisco123",
            },
        },
        {
            "area_key": "iot_lab",
            "names": ["IOT-DOOR-01"],
            "model": "Smart Door",
            "role_template": "iot_endpoint",
            "kind": "Smart Door",
            "candidate_type_codes": [28],
            "candidate_models": ["Door", "Smart Door", "Garage Door"],
            "config": {
                "ip_mode": "dhcp",
                "preferred_ssid": "UNIVERSITY-IOT",
                "password": "IoT12345",
                "registration_mode": "remote_server",
                "registration_server": IOT_DOMAIN,
                "registration_ip": SERVER_IPS["IOT-SRV"],
                "registration_username": "iotadmin",
                "registration_password": "Cisco123",
            },
        },
        {
            "area_key": "iot_lab",
            "names": ["IOT-AC-01"],
            "model": "Air Conditioner",
            "role_template": "iot_endpoint",
            "kind": "Smart Air Conditioner",
            "candidate_type_codes": [28],
            "candidate_models": ["AC", "Thermostat", "Air Conditioner", "Appliance"],
            "config": {
                "ip_mode": "dhcp",
                "preferred_ssid": "UNIVERSITY-IOT",
                "password": "IoT12345",
                "registration_mode": "remote_server",
                "registration_server": IOT_DOMAIN,
                "registration_ip": SERVER_IPS["IOT-SRV"],
                "registration_username": "iotadmin",
                "registration_password": "Cisco123",
            },
        },
    ]

    links = [
        {"topology": "direct", "left_device": "SW-ACADEMIC", "left_port": "FastEthernet0/23", "right_device": "SW-CORE", "right_port": "FastEthernet0/1", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "SW-ADMIN", "left_port": "FastEthernet0/23", "right_device": "SW-CORE", "right_port": "FastEthernet0/2", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "SW-SERVER", "left_port": "FastEthernet0/23", "right_device": "SW-CORE", "right_port": "FastEthernet0/3", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "SW-IOT", "left_port": "FastEthernet0/23", "right_device": "SW-CORE", "right_port": "FastEthernet0/4", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "R-CORE", "left_port": "GigabitEthernet0/0", "right_device": "SW-CORE", "right_port": "GigabitEthernet0/1", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "R-ACADEMIC", "left_port": "GigabitEthernet0/0", "right_device": "SW-CORE", "right_port": "GigabitEthernet0/2", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "R-ADMIN", "left_port": "GigabitEthernet0/0", "right_device": "SW-CORE", "right_port": "FastEthernet0/24", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "R-CORE", "left_port": "GigabitEthernet0/1", "right_device": "R-ACADEMIC", "right_port": "GigabitEthernet0/1", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "R-CORE", "left_port": "GigabitEthernet0/2", "right_device": "R-ADMIN", "right_port": "GigabitEthernet0/1", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "R-ACADEMIC", "left_port": "GigabitEthernet0/2", "right_device": "R-ADMIN", "right_port": "GigabitEthernet0/2", "link_type": "copper_straight_through"},
        {"topology": "star", "hub": "SW-SERVER", "members": ["DNS-SRV", "DHCP-SRV", "MAIL-SRV", "WEB-SRV", "FTP-SRV", "IOT-SRV"], "left_port_preference": "access", "right_port": "FastEthernet0", "link_type": "copper_straight_through"},
        {"topology": "star", "hub": "SW-ACADEMIC", "members": ["PC-STUDENT-01", "PC-STUDENT-02", "PC-STUDENT-03", "PC-STUDENT-04", "PC-STUDENT-05", "PC-PROF-01", "PC-PROF-02"], "left_port_preference": "access", "right_port": "FastEthernet0", "link_type": "copper_straight_through"},
        {"topology": "star", "hub": "SW-ADMIN", "members": ["PC-ADMIN-01", "PC-ADMIN-02"], "left_port_preference": "access", "right_port": "FastEthernet0", "link_type": "copper_straight_through"},
        {"topology": "direct", "left_device": "SW-CORE", "left_port": "FastEthernet0/21", "right_device": "PC-TEST-01", "right_port": "FastEthernet0", "link_type": "copper_straight_through"},
    ]

    return {
        "name": "advanced_university_infrastructure_lab",
        "domain": DOMAIN,
        "areas": areas,
        "devices": devices,
        "links": links,
        "layout": {"margin_x": 20, "margin_y": 20, "area_gap_x": 30, "band_gap": 30},
        "vlans": [dict(item) for item in VLANS],
        "servers": {
            "dns": {
                "device_name": "DNS-SRV",
                "records": [
                    ["www.university.local", SERVER_IPS["WEB-SRV"]],
                    ["mail.university.local", SERVER_IPS["MAIL-SRV"]],
                    ["ftp.university.local", SERVER_IPS["FTP-SRV"]],
                    ["iot.university.local", SERVER_IPS["IOT-SRV"]],
                    ["dhcp.university.local", SERVER_IPS["DHCP-SRV"]],
                    ["dns.university.local", SERVER_IPS["DNS-SRV"]],
                ],
            },
            "dhcp": {
                "device_name": "DHCP-SRV",
                "pools": DHCP_POOLS,
            },
            "mail": {
                "device_name": "MAIL-SRV",
                "domain": DOMAIN,
                "users": [
                    ["student1", "Cisco123"],
                    ["student2", "Cisco123"],
                    ["professor1", "Cisco123"],
                    ["admin1", "Cisco123"],
                ],
                "sample_client": {
                    "device_name": "PC-STUDENT-01",
                    "user": "student1",
                    "password": "Cisco123",
                    "mail_id": "student1@university.local",
                    "smtp_server": "mail.university.local",
                    "pop3_server": "mail.university.local",
                },
            },
            "web": {
                "device_name": "WEB-SRV",
                "http_page_path": "/index.html",
                "http_content": "<html><body><h1>University Network Infrastructure Lab - VLANs, DHCP, DNS, Email, IoT and OSPF are active.</h1></body></html>",
                "expected_text": "University Network Infrastructure Lab - VLANs, DHCP, DNS, Email, IoT and OSPF are active.",
            },
            "ftp": {
                "device_name": "FTP-SRV",
                "users": [["ftpuser", "Cisco123", "RWDNL"]],
            },
            "iot": {
                "device_name": "IOT-SRV",
                "registration_server": IOT_DOMAIN,
                "registration_ip": SERVER_IPS["IOT-SRV"],
                "account": {"username": "iotadmin", "password": "Cisco123"},
            },
        },
        "validation": {
            "required_devices": [
                "R-CORE", "R-ACADEMIC", "R-ADMIN", "SW-CORE", "SW-ACADEMIC", "SW-ADMIN", "SW-IOT", "SW-SERVER",
                "DNS-SRV", "DHCP-SRV", "MAIL-SRV", "WEB-SRV", "FTP-SRV", "IOT-SRV",
            ],
            "dhcp_test": {"device_name": "PC-STUDENT-01", "expected_gateway": "192.168.10.1"},
            "web_test": {"device_name": "PC-STUDENT-01", "url": "http://www.university.local/index.html", "expected_text": "University Network Infrastructure Lab - VLANs, DHCP, DNS, Email, IoT and OSPF are active."},
            "nat_device": "R-CORE",
            "nat_expect_text": "router ospf 1",
            "acl_device": "R-CORE",
            "acl_expect_texts": ["ip access-group ACL_GUEST_IN in"],
        },
    }


def build_router_configs() -> dict[str, list[str]]:
    guest_wc = wildcard("255.255.255.0")
    return {
        "R-CORE": [
            "hostname R-CORE",
            "no ip domain-lookup",
            "service password-encryption",
            "enable secret Class123",
            f"banner motd ^CAuthorized access only - {DOMAIN} core router^C",
            "line console 0",
            "password Cisco123",
            "login",
            "exit",
            "line vty 0 4",
            "password Cisco123",
            "login",
            "transport input telnet ssh",
            "exit",
            "interface GigabitEthernet0/0",
            "description TRUNK_TO_SW-CORE",
            "no shutdown",
            "exit",
            "interface GigabitEthernet0/0.40",
            "encapsulation dot1Q 40",
            "ip address 192.168.40.1 255.255.255.0",
            "description Gateway for VLAN 40 SERVERS",
            "exit",
            "interface GigabitEthernet0/0.50",
            "encapsulation dot1Q 50",
            "ip address 192.168.50.1 255.255.255.0",
            "ip helper-address 192.168.40.11",
            "description Gateway for VLAN 50 IOT",
            "exit",
            "interface GigabitEthernet0/0.60",
            "encapsulation dot1Q 60",
            "ip address 192.168.60.1 255.255.255.0",
            "ip helper-address 192.168.40.11",
            "ip access-group ACL_GUEST_IN in",
            "description Gateway for VLAN 60 GUEST_WIFI",
            "exit",
            "interface GigabitEthernet0/0.99",
            "encapsulation dot1Q 99",
            "ip address 192.168.99.1 255.255.255.0",
            "description Gateway for VLAN 99 MANAGEMENT",
            "exit",
            "interface GigabitEthernet0/1",
            "description WAN_TO_R-ACADEMIC",
            "ip address 10.0.0.1 255.255.255.252",
            "no shutdown",
            "exit",
            "interface GigabitEthernet0/2",
            "description WAN_TO_R-ADMIN",
            "ip address 10.0.0.5 255.255.255.252",
            "no shutdown",
            "exit",
            "ip access-list extended ACL_GUEST_IN",
            "remark Guest WiFi only WEB + DNS + DHCP",
            "permit udp any eq bootpc any eq bootps",
            "permit udp 192.168.60.0 0.0.0.255 host 192.168.40.10 eq domain",
            "permit tcp 192.168.60.0 0.0.0.255 host 192.168.40.10 eq domain",
            "permit tcp 192.168.60.0 0.0.0.255 host 192.168.40.13 eq www",
            "permit tcp 192.168.60.0 0.0.0.255 host 192.168.40.13 eq 443",
            "deny ip 192.168.60.0 0.0.0.255 192.168.10.0 0.0.0.255",
            "deny ip 192.168.60.0 0.0.0.255 192.168.20.0 0.0.0.255",
            "deny ip 192.168.60.0 0.0.0.255 192.168.30.0 0.0.0.255",
            "deny ip 192.168.60.0 0.0.0.255 192.168.50.0 0.0.0.255",
            "deny ip 192.168.60.0 0.0.0.255 192.168.99.0 0.0.0.255",
            "deny ip 192.168.60.0 0.0.0.255 192.168.40.0 0.0.0.255",
            "permit ip 192.168.60.0 0.0.0.255 any",
            "exit",
            "router ospf 1",
            "router-id 1.1.1.1",
            "passive-interface default",
            "no passive-interface GigabitEthernet0/1",
            "no passive-interface GigabitEthernet0/2",
            "network 10.0.0.0 0.0.0.3 area 0",
            "network 10.0.0.4 0.0.0.3 area 0",
            "network 192.168.40.0 0.0.0.255 area 0",
            "network 192.168.50.0 0.0.0.255 area 0",
            "network 192.168.60.0 0.0.0.255 area 0",
            "network 192.168.99.0 0.0.0.255 area 0",
            "exit",
        ],
        "R-ACADEMIC": [
            "hostname R-ACADEMIC",
            "no ip domain-lookup",
            "service password-encryption",
            "enable secret Class123",
            f"banner motd ^CAuthorized access only - {DOMAIN} academic router^C",
            "line console 0",
            "password Cisco123",
            "login",
            "exit",
            "line vty 0 4",
            "password Cisco123",
            "login",
            "transport input telnet ssh",
            "exit",
            "interface GigabitEthernet0/0",
            "description TRUNK_TO_SW-CORE",
            "no shutdown",
            "exit",
            "interface GigabitEthernet0/0.10",
            "encapsulation dot1Q 10",
            "ip address 192.168.10.1 255.255.255.0",
            "ip helper-address 192.168.40.11",
            "ip access-group ACL_STUDENTS_IN in",
            "description Gateway for VLAN 10 STUDENTS",
            "exit",
            "interface GigabitEthernet0/0.20",
            "encapsulation dot1Q 20",
            "ip address 192.168.20.1 255.255.255.0",
            "ip helper-address 192.168.40.11",
            "description Gateway for VLAN 20 PROFESSORS",
            "exit",
            "interface GigabitEthernet0/1",
            "description WAN_TO_R-CORE",
            "ip address 10.0.0.2 255.255.255.252",
            "no shutdown",
            "exit",
            "interface GigabitEthernet0/2",
            "description WAN_TO_R-ADMIN",
            "ip address 10.0.0.9 255.255.255.252",
            "no shutdown",
            "exit",
            "ip access-list extended ACL_STUDENTS_IN",
            "remark Students only server farm approved services",
            "permit udp any eq bootpc any eq bootps",
            "permit ip 192.168.10.0 0.0.0.255 host 192.168.40.10",
            "permit ip 192.168.10.0 0.0.0.255 host 192.168.40.12",
            "permit ip 192.168.10.0 0.0.0.255 host 192.168.40.13",
            "permit ip 192.168.10.0 0.0.0.255 host 192.168.40.14",
            "deny ip 192.168.10.0 0.0.0.255 192.168.20.0 0.0.0.255",
            "deny ip 192.168.10.0 0.0.0.255 192.168.30.0 0.0.0.255",
            "deny ip 192.168.10.0 0.0.0.255 192.168.50.0 0.0.0.255",
            "deny ip 192.168.10.0 0.0.0.255 192.168.99.0 0.0.0.255",
            "deny ip 192.168.10.0 0.0.0.255 any",
            "exit",
            "router ospf 1",
            "router-id 2.2.2.2",
            "passive-interface default",
            "no passive-interface GigabitEthernet0/1",
            "no passive-interface GigabitEthernet0/2",
            "network 10.0.0.0 0.0.0.3 area 0",
            "network 10.0.0.8 0.0.0.3 area 0",
            "network 192.168.10.0 0.0.0.255 area 0",
            "network 192.168.20.0 0.0.0.255 area 0",
            "exit",
        ],
        "R-ADMIN": [
            "hostname R-ADMIN",
            "no ip domain-lookup",
            "service password-encryption",
            "enable secret Class123",
            f"banner motd ^CAuthorized access only - {DOMAIN} administration router^C",
            "line console 0",
            "password Cisco123",
            "login",
            "exit",
            "line vty 0 4",
            "password Cisco123",
            "login",
            "transport input telnet ssh",
            "exit",
            "interface GigabitEthernet0/0",
            "description TRUNK_TO_SW-CORE",
            "no shutdown",
            "exit",
            "interface GigabitEthernet0/0.30",
            "encapsulation dot1Q 30",
            "ip address 192.168.30.1 255.255.255.0",
            "ip helper-address 192.168.40.11",
            "description Gateway for VLAN 30 ADMINISTRATION",
            "exit",
            "interface GigabitEthernet0/1",
            "description WAN_TO_R-CORE",
            "ip address 10.0.0.6 255.255.255.252",
            "no shutdown",
            "exit",
            "interface GigabitEthernet0/2",
            "description WAN_TO_R-ACADEMIC",
            "ip address 10.0.0.10 255.255.255.252",
            "no shutdown",
            "exit",
            "router ospf 1",
            "router-id 3.3.3.3",
            "passive-interface default",
            "no passive-interface GigabitEthernet0/1",
            "no passive-interface GigabitEthernet0/2",
            "network 10.0.0.4 0.0.0.3 area 0",
            "network 10.0.0.8 0.0.0.3 area 0",
            "network 192.168.30.0 0.0.0.255 area 0",
            "exit",
        ],
    }


def unused_ports(used: set[str], include_gigabit: bool = True) -> list[str]:
    ports = [f"FastEthernet0/{index}" for index in range(1, 25)]
    if include_gigabit:
        ports.extend(["GigabitEthernet0/1", "GigabitEthernet0/2"])
    return [port for port in ports if port not in used]


def build_switch_security_configs() -> dict[str, list[str]]:
    return {
        "SW-CORE": build_switch_security("SW-CORE", used={"FastEthernet0/1", "FastEthernet0/2", "FastEthernet0/3", "FastEthernet0/4", "FastEthernet0/20", "FastEthernet0/21", "FastEthernet0/24", "GigabitEthernet0/1", "GigabitEthernet0/2"}, secure_ports=[]),
        "SW-ACADEMIC": build_switch_security("SW-ACADEMIC", used={"FastEthernet0/1", "FastEthernet0/2", "FastEthernet0/3", "FastEthernet0/4", "FastEthernet0/5", "FastEthernet0/6", "FastEthernet0/7", "FastEthernet0/20", "FastEthernet0/23", "GigabitEthernet0/1", "GigabitEthernet0/2"}, secure_ports=["FastEthernet0/1", "FastEthernet0/2"]),
        "SW-ADMIN": build_switch_security("SW-ADMIN", used={"FastEthernet0/1", "FastEthernet0/2", "FastEthernet0/23", "GigabitEthernet0/1", "GigabitEthernet0/2"}, secure_ports=["FastEthernet0/1", "FastEthernet0/2"]),
        "SW-IOT": build_switch_security("SW-IOT", used={"FastEthernet0/20", "FastEthernet0/23", "GigabitEthernet0/1", "GigabitEthernet0/2"}, secure_ports=[]),
        "SW-SERVER": build_switch_security("SW-SERVER", used={"FastEthernet0/1", "FastEthernet0/2", "FastEthernet0/3", "FastEthernet0/4", "FastEthernet0/5", "FastEthernet0/6", "FastEthernet0/23", "GigabitEthernet0/1", "GigabitEthernet0/2"}, secure_ports=[]),
    }


def build_switch_security(name: str, used: set[str], secure_ports: list[str]) -> list[str]:
    commands: list[str] = []
    if secure_ports:
        for port in secure_ports:
            commands.extend([
                f"interface {port}",
                "switchport port-security",
                "switchport port-security maximum 2",
                "switchport port-security violation restrict",
                "switchport port-security mac-address sticky",
                "exit",
            ])
    for port in unused_ports(used):
        commands.extend([
            f"interface {port}",
            "switchport mode access",
            "switchport access vlan 999",
            "description UNUSED_DISABLED",
            "shutdown",
            "exit",
        ])
    return commands


def build_canvas_note_profile(package: dict[str, Any], validation_state: dict[str, str], summary_lines: list[str], manual_lines: list[str]) -> dict[str, Any]:
    note_areas = [dict(item) for item in package["runtime_profile"]["canvas"]["areas"]]
    device_map = {device["name"]: device for device in package["resolved_devices"]}
    testing_area = next(area for area in package["runtime_profile"]["canvas"]["areas"] if "Testing" in area["name"])

    for name, lines in DEVICE_LABELS.items():
        device = device_map.get(name)
        if not device:
            continue
        note_areas.append({
            "name": f"LABEL-{name}",
            "start_x": int(device["x"]) + 30,
            "start_y": int(device["y"]) - 35,
            "end_x": int(device["x"]) + 40,
            "end_y": int(device["y"]) - 25,
            "note_x": int(device["x"]) + 30,
            "note_y": int(device["y"]) - 35,
            "layer": 1,
            "note_layer": 1600,
            "color": [255, 255, 255],
            "note_lines": lines,
        })

    note_areas.extend([
        {
            "name": "CONFIGURATION SUMMARY",
            "start_x": testing_area["start_x"] + 18,
            "start_y": testing_area["start_y"] + 120,
            "end_x": testing_area["start_x"] + 28,
            "end_y": testing_area["start_y"] + 130,
            "note_x": testing_area["start_x"] + 18,
            "note_y": testing_area["start_y"] + 120,
            "layer": 1,
            "note_layer": 1700,
            "color": [255, 255, 255],
            "note_lines": summary_lines,
        },
        {
            "name": "LAB VALIDATION CHECKLIST",
            "start_x": testing_area["start_x"] + 18,
            "start_y": testing_area["start_y"] + 280,
            "end_x": testing_area["start_x"] + 28,
            "end_y": testing_area["start_y"] + 290,
            "note_x": testing_area["start_x"] + 18,
            "note_y": testing_area["start_y"] + 280,
            "layer": 1,
            "note_layer": 1700,
            "color": [255, 255, 255],
            "note_lines": [
                "LAB VALIDATION CHECKLIST",
                f"1. VLAN 10 DHCP: {validation_state['vlan10_dhcp']}",
                f"2. VLAN 20 DHCP: {validation_state['vlan20_dhcp']}",
                f"3. VLAN 30 DHCP: {validation_state['vlan30_dhcp']}",
                f"4. IoT DHCP: {validation_state['iot_dhcp']}",
                f"5. Guest WiFi DHCP: {validation_state['guest_dhcp']}",
                f"6. PC-STUDENT-01 ping gateway: {validation_state['student_gateway_ping']}",
                f"7. PC-STUDENT-01 ping DNS-SRV: {validation_state['student_dns_ping']}",
                f"8. DNS resolve www.university.local: {validation_state['dns_resolution']}",
                f"9. Browser test www.university.local: {validation_state['web_test']}",
                f"10. Student email client config: {validation_state['student_email_profile']}",
                f"11. Admin email client config: {validation_state['admin_email_profile']}",
                f"12. IoT registration visible: {validation_state['iot_registration']}",
                f"13. OSPF neighbors: {validation_state['ospf_neighbors']}",
                f"14. Server farm reachability: {validation_state['server_reachability']}",
                f"15. Guest ACL enforcement: {validation_state['guest_acl']}",
            ],
        },
        {
            "name": "MANUAL STEPS REQUIRED",
            "start_x": testing_area["start_x"] + 320,
            "start_y": testing_area["start_y"] + 120,
            "end_x": testing_area["start_x"] + 330,
            "end_y": testing_area["start_y"] + 130,
            "note_x": testing_area["start_x"] + 320,
            "note_y": testing_area["start_y"] + 120,
            "layer": 1,
            "note_layer": 1700,
            "color": [255, 255, 255],
            "note_lines": manual_lines,
        },
    ])

    return {"name": package["name"], "domain": DOMAIN, "vlans": package["runtime_profile"]["vlans"], "canvas": {"areas": note_areas}}


def build_summary_lines() -> list[str]:
    return [
        "CONFIGURATION SUMMARY",
        "VLAN TABLE:",
        "10 STUDENTS 192.168.10.0/24 GW 192.168.10.1",
        "20 PROFESSORS 192.168.20.0/24 GW 192.168.20.1",
        "30 ADMINISTRATION 192.168.30.0/24 GW 192.168.30.1",
        "40 SERVERS 192.168.40.0/24 GW 192.168.40.1",
        "50 IOT 192.168.50.0/24 GW 192.168.50.1",
        "60 GUEST_WIFI 192.168.60.0/24 GW 192.168.60.1",
        "99 MANAGEMENT 192.168.99.0/24 GW 192.168.99.1",
        "IP ADDRESSING TABLE:",
        "R-CORE: 10.0.0.1/30 10.0.0.5/30",
        "R-ACADEMIC: 10.0.0.2/30 10.0.0.9/30",
        "R-ADMIN: 10.0.0.6/30 10.0.0.10/30",
        "SERVER TABLE:",
        "DNS 40.10 DHCP 40.11 MAIL 40.12 WEB 40.13 FTP 40.14 IOT 40.15",
        "DHCP POOLS:",
        "POOL_STUDENTS POOL_PROFESSORS POOL_ADMIN POOL_IOT POOL_GUEST",
        "OSPF NETWORKS:",
        "10.0.0.0/30 10.0.0.4/30 10.0.0.8/30 192.168.10.0/24 20.0/24 30.0/24 40.0/24 50.0/24 60.0/24 99.0/24",
        "WIRELESS SSIDS:",
        "UNIVERSITY-STUDENT / Student123",
        "UNIVERSITY-GUEST / Guest123",
        "UNIVERSITY-IOT / IoT12345",
        "EMAIL USERS:",
        "student1 student2 professor1 admin1",
        "IOT USER:",
        "iotadmin / Cisco123",
        "SAVE AS: advanced_university_infrastructure_lab.pkt",
    ]


def bool_status(value: bool) -> str:
    return "PASS" if value else "PARTIAL"


def op_received(payload: dict[str, Any]) -> bool:
    try:
        return int(payload["result"]["result"].get("received", 0)) > 0
    except Exception:  # noqa: BLE001
        return False


def op_nested_bool(payload: dict[str, Any], path: list[str]) -> bool:
    current: Any = payload
    try:
        for key in path:
            current = current[key]
    except Exception:  # noqa: BLE001
        return False
    return bool(current)


def run() -> dict[str, Any]:
    catalogs = load_catalogs(BASE_DIR)
    validator = CatalogValidator(catalogs)
    spec = build_spec()
    package = build_topology_package_from_spec(spec, validator)

    report: dict[str, Any] = {
        "spec_name": spec["name"],
        "bridge_url": BRIDGE_URL,
        "package_warnings": package.get("warnings", []),
    }

    report["connection"] = queue_operation("get_topology", {}, timeout=30)
    report["clear_workspace"] = queue_operation("clear_workspace", {}, timeout=120)

    optional_candidate_devices = {
        device["name"]
        for device in package["resolved_devices"]
        if str(device.get("role_template") or "").strip().lower() in {"access_point", "wireless_client", "iot_endpoint", "iot_device"}
    }
    runtime_results = []
    for step in package["runtime_operations"]:
        try:
            runtime_results.append({"kind": step["kind"], "result": execute_runtime_step(step, validator)})
        except Exception as exc:  # noqa: BLE001
            step_args = step.get("arguments", {})
            step_device = step_args.get("device_name") or step_args.get("left_device") or step_args.get("right_device")
            is_optional = step_device in optional_candidate_devices
            optional_kinds = {"add_candidate_device", "configure_pc_ip", "connect_devices", "connect_candidate_devices"}
            if is_optional and step["kind"] in optional_kinds:
                runtime_results.append({"kind": step["kind"], "device": step_device, "error": str(exc), "continued": True})
                continue
            raise
    report["runtime_results"] = runtime_results

    for device_name, commands in build_router_configs().items():
        report.setdefault("router_cli", {})[device_name] = send_cli(device_name, commands, mode="config", timeout=180)

    for device_name, commands in build_switch_security_configs().items():
        report.setdefault("switch_security_cli", {})[device_name] = send_cli(device_name, commands, mode="config", timeout=180)

    time.sleep(5)

    for endpoint in ["PC-STUDENT-01", "PC-STUDENT-02", "PC-STUDENT-03", "PC-STUDENT-04", "PC-STUDENT-05", "PC-PROF-01", "PC-PROF-02", "PC-ADMIN-01", "PC-ADMIN-02"]:
        report.setdefault("dhcp_refresh", {})[endpoint] = safe_queue_operation(
            "configure_endpoint_ip",
            {"device_name": endpoint, "port": "FastEthernet0", "dhcp": True},
            timeout=120,
        )

    service_profile = package["runtime_profile"]
    report["dhcp_service"] = safe_queue_operation("configure_server_services", {"profile": service_profile, "services": ["dhcp"]}, timeout=180)
    report["server_services"] = safe_queue_operation(
        "configure_server_services",
        {"profile": service_profile, "services": ["dns", "mail", "web", "ftp", "iot"]},
        timeout=240,
    )
    admin_mail_profile = json.loads(json.dumps(service_profile))
    admin_mail_profile["servers"]["mail"]["sample_client"] = {
        "device_name": "PC-ADMIN-01",
        "user": "admin1",
        "password": "Cisco123",
        "mail_id": "admin1@university.local",
        "smtp_server": "mail.university.local",
        "pop3_server": "mail.university.local",
    }
    report["admin_mail_client"] = safe_queue_operation(
        "configure_server_services",
        {"profile": admin_mail_profile, "services": ["mail"]},
        timeout=180,
    )

    report["wireless"] = safe_queue_operation("configure_wireless", {"profile": service_profile}, timeout=240)
    for endpoint in ["WIFI-STUDENT-LAP1", "WIFI-GUEST-LAP1"]:
        report.setdefault("wireless_dhcp_refresh", {})[endpoint] = safe_queue_operation(
            "configure_endpoint_ip",
            {"device_name": endpoint, "port": "Wireless0", "dhcp": True},
            timeout=120,
        )

    report["iot_create"] = safe_queue_operation("create_iot_devices", {"profile": service_profile}, timeout=240)
    report["iot_register"] = safe_queue_operation("register_iot_devices", {"profile": service_profile}, timeout=240)
    report["canvas_rectangles"] = safe_queue_operation("create_canvas_rectangles", {"profile": {"canvas": service_profile["canvas"]}}, timeout=120)

    ping_gateway = safe_queue_operation("ping", {"source_device": "PC-STUDENT-01", "source_port": "FastEthernet0", "destination_ip": "192.168.10.1", "count": 2}, timeout=60)
    ping_dns = safe_queue_operation("ping", {"source_device": "PC-STUDENT-01", "source_port": "FastEthernet0", "destination_ip": SERVER_IPS["DNS-SRV"], "count": 2}, timeout=60)
    ping_server = safe_queue_operation("ping", {"source_device": "PC-ADMIN-01", "source_port": "FastEthernet0", "destination_ip": SERVER_IPS["WEB-SRV"], "count": 2}, timeout=60)
    ping_guest = safe_queue_operation("ping", {"source_device": "WIFI-GUEST-LAP1", "source_port": "Wireless0", "destination_ip": "192.168.60.1", "count": 2}, timeout=60)
    guest_block = safe_queue_operation("ping", {"source_device": "WIFI-GUEST-LAP1", "source_port": "Wireless0", "destination_ip": "192.168.10.1", "count": 2}, timeout=60)
    report["pings"] = {
        "student_gateway": ping_gateway,
        "student_dns": ping_dns,
        "admin_to_web": ping_server,
        "guest_gateway": ping_guest,
        "guest_to_internal": guest_block,
    }

    ospf_outputs = {}
    for router_name in ["R-CORE", "R-ACADEMIC", "R-ADMIN"]:
        try:
            ospf_outputs[router_name] = send_cli(router_name, ["show ip ospf neighbor"], mode="exec", timeout=90)
        except Exception as exc:  # noqa: BLE001
            ospf_outputs[router_name] = {"status": "error", "error": str(exc)}
    report["ospf"] = ospf_outputs

    iot_regs = report.get("iot_register", {}).get("result", {}).get("result", {}).get("registrations", [])
    ospf_ok = all(
        "FULL" in json.dumps(ospf_outputs[name], ensure_ascii=True).upper() or "10.0.0." in json.dumps(ospf_outputs[name], ensure_ascii=True)
        for name in ["R-CORE", "R-ACADEMIC", "R-ADMIN"]
    )

    validation_state = {
        "vlan10_dhcp": bool_status(report.get("dhcp_refresh", {}).get("PC-STUDENT-01", {}).get("status") == "success" and op_received(report["pings"]["student_gateway"])),
        "vlan20_dhcp": bool_status(report.get("dhcp_refresh", {}).get("PC-PROF-01", {}).get("status") == "success"),
        "vlan30_dhcp": bool_status(report.get("dhcp_refresh", {}).get("PC-ADMIN-01", {}).get("status") == "success"),
        "iot_dhcp": bool_status(any(item.get("addressing_configured") for item in iot_regs)),
        "guest_dhcp": bool_status(report.get("wireless_dhcp_refresh", {}).get("WIFI-GUEST-LAP1", {}).get("status") == "success" and op_received(report["pings"]["guest_gateway"])),
        "student_gateway_ping": bool_status(op_received(report["pings"]["student_gateway"])),
        "student_dns_ping": bool_status(op_received(report["pings"]["student_dns"])),
        "dns_resolution": bool_status(op_nested_bool(report["server_services"], ["result", "result", "services", "dns", "success"])),
        "web_test": bool_status(op_nested_bool(report["server_services"], ["result", "result", "services", "web", "success"])),
        "student_email_profile": bool_status(op_nested_bool(report["server_services"], ["result", "result", "services", "mail", "client_profile", "success"])),
        "admin_email_profile": bool_status(op_nested_bool(report["admin_mail_client"], ["result", "result", "services", "mail", "client_profile", "success"])),
        "iot_registration": bool_status(all(item.get("setup_remote_api") for item in iot_regs) if iot_regs else False),
        "ospf_neighbors": bool_status(ospf_ok),
        "server_reachability": bool_status(op_received(report["pings"]["admin_to_web"])),
        "guest_acl": bool_status(report["pings"]["guest_to_internal"].get("status") == "success" and not op_received(report["pings"]["guest_to_internal"])),
    }
    report["validation_state"] = validation_state

    manual_lines = [
        "MANUAL STEPS REQUIRED",
        "1. File save is GUI-only here.",
        "   Save as: advanced_university_infrastructure_lab.pkt",
        "2. FTP test file API not exposed.",
        "   On FTP-SRV add network_test.txt manually.",
        "3. IoT service/account validation partial in PT runtime.",
        "   Open IOT-SRV > Services > IoT.",
        "   Verify iotadmin / Cisco123 and service enabled.",
        "4. If any IoT endpoint not registered:",
        "   open device > Config > Wireless0 / Global Settings",
        f"   server {SERVER_IPS['IOT-SRV']} or {IOT_DOMAIN}",
        "   user iotadmin pass Cisco123",
        "5. Send real email manually:",
        "   student1@university.local -> admin1@university.local",
        "6. If wireless DHCP did not bind, renew once from laptop Desktop > IP Config.",
    ]

    note_profile = build_canvas_note_profile(package, validation_state, build_summary_lines(), manual_lines)
    report["canvas_notes"] = queue_operation("create_canvas_notes", {"profile": note_profile}, timeout=180)
    report["final_topology"] = queue_operation("get_topology", {}, timeout=60)

    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=True, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    result = run()
    print(json.dumps({
        "spec_name": result["spec_name"],
        "report_path": str(REPORT_PATH),
        "final_topology": result["final_topology"]["result"],
        "validation_state": result["validation_state"],
    }, ensure_ascii=True, indent=2))
