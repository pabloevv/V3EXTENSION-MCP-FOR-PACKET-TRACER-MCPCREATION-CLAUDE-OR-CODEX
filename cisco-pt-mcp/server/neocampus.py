from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .advanced import (
    ACLApplicationSpec,
    ACLRuleSpec,
    ACLSpec,
    AccessPortSpec,
    DHCPPoolSpec,
    TrunkPortSpec,
    VLANSpec,
    build_acl_config,
    wildcard_from_subnet_mask,
)


def build_neocampus_university_package() -> dict[str, Any]:
    vlans = [
        VLANSpec(10, "ADMIN", "10.10.10.0", "255.255.255.0", "10.10.10.1"),
        VLANSpec(20, "FACULTY", "10.10.20.0", "255.255.255.0", "10.10.20.1"),
        VLANSpec(30, "STUDENTS", "10.10.30.0", "255.255.255.0", "10.10.30.1"),
        VLANSpec(40, "LABS", "10.10.40.0", "255.255.255.0", "10.10.40.1"),
        VLANSpec(50, "SERVERS", "10.10.50.0", "255.255.255.0", "10.10.50.1"),
        VLANSpec(60, "LIBRARY", "10.10.60.0", "255.255.255.0", "10.10.60.1"),
        VLANSpec(70, "IOT", "10.10.70.0", "255.255.255.0", "10.10.70.1"),
        VLANSpec(80, "GUEST", "10.10.80.0", "255.255.255.0", "10.10.80.1"),
        VLANSpec(90, "MGMT", "10.10.90.0", "255.255.255.0", "10.10.90.1"),
        VLANSpec(99, "NATIVE-BLACKHOLE", "0.0.0.0", "255.255.255.255", "0.0.0.0"),
    ]
    server_hosts = [
        {"name": "DHCP-SRV", "ip": "10.10.50.10", "model": "Server-PT"},
        {"name": "DNS-SRV", "ip": "10.10.50.11", "model": "Server-PT"},
        {"name": "MAIL-SRV", "ip": "10.10.50.12", "model": "Server-PT"},
        {"name": "WEB-SRV", "ip": "10.10.50.13", "model": "Server-PT"},
        {"name": "FTP-SRV", "ip": "10.10.50.14", "model": "Server-PT"},
        {"name": "IOT-SRV", "ip": "10.10.50.15", "model": "Server-PT"},
        {"name": "INET-SRV", "ip": "198.51.100.10", "model": "Server-PT"},
    ]
    end_hosts = [
        {"name": "ADMIN-PC1", "model": "PC-PT", "vlan": 10},
        {"name": "ADMIN-PC2", "model": "PC-PT", "vlan": 10},
        {"name": "PROF-PC1", "model": "PC-PT", "vlan": 20},
        {"name": "PROF-PC2", "model": "PC-PT", "vlan": 20},
        {"name": "STUD-PC1", "model": "PC-PT", "vlan": 30},
        {"name": "STUD-PC2", "model": "PC-PT", "vlan": 30},
        {"name": "STUD-PC3", "model": "PC-PT", "vlan": 30},
        {"name": "STUD-PC4", "model": "PC-PT", "vlan": 30},
        {"name": "LAB-PC1", "model": "PC-PT", "vlan": 40},
        {"name": "LAB-PC2", "model": "PC-PT", "vlan": 40},
        {"name": "LAB-PC3", "model": "PC-PT", "vlan": 40},
        {"name": "LAB-PC4", "model": "PC-PT", "vlan": 40},
        {"name": "LIB-PC1", "model": "PC-PT", "vlan": 60},
        {"name": "LIB-PC2", "model": "PC-PT", "vlan": 60},
        {"name": "MGMT-PC1", "model": "PC-PT", "vlan": 90},
        {"name": "GUEST-PC1", "model": "PC-PT", "vlan": 80},
    ]
    unsupported_runtime = {
        "wireless": [
            {"name": "AP-STUDENT", "model": "wireless_access_point", "vlan": 30},
            {"name": "AP-GUEST", "model": "wireless_access_point", "vlan": 80},
            {"name": "STUD-PHONE1", "model": "smartphone", "ssid": "NeoCampus-Students"},
            {"name": "GUEST-PHONE1", "model": "smartphone", "ssid": "NeoCampus-Guest"},
            {"name": "IOT-TABLET1", "model": "tablet", "role": "iot_admin"},
            {"name": "IOT-TABLET2", "model": "tablet", "role": "iot_admin"},
        ],
        "iot": [
            {"name": "IOT-DOOR-A101", "type": "Smart Door"},
            {"name": "IOT-LIGHT-LAB1", "type": "Smart Light"},
            {"name": "IOT-SMOKE-LAB1", "type": "Smoke Detector"},
            {"name": "IOT-TEMP-DC1", "type": "Temperature Sensor"},
            {"name": "IOT-CAM-LIB1", "type": "Camera"},
            {"name": "IOT-MOTION-HALL1", "type": "Motion Sensor"},
            {"name": "IOT-SPRINKLER-GARDEN1", "type": "Sprinkler"},
            {"name": "IOT-FAN-LAB1", "type": "Smart Fan"},
        ],
    }
    devices = _build_devices(server_hosts, end_hosts)
    links = _build_links()
    switches = _build_switch_configs(vlans)
    routers = _build_router_configs()
    acls = _build_acl_specs()
    acl_commands = build_acl_config(acls)
    pools = _build_dhcp_pools()
    wireless_plan = _build_wireless_plan()
    iot_plan = _build_iot_plan()
    canvas_plan = _build_canvas_plan()
    runtime_profile = _build_runtime_profile(vlans, pools, wireless_plan, iot_plan, canvas_plan)
    runtime_operations = _build_runtime_operations(devices, links, server_hosts, end_hosts, switches, routers, acl_commands)
    return {
        "name": "neocampus_university_infrastructure",
        "description": "Hierarchical campus topology with VLANs, DHCP relay, ACLs, NAT, centralized servers, wireless plan, and IoT plan.",
        "execution_supported": True,
        "execution_scope": {
            "supported": [
                "device placement",
                "cabling",
                "router and switch CLI baseline",
                "static server IP addressing",
                "DHCP mode on supported PCs",
            ],
            "partial": [
                "server service enablement",
                "wireless client onboarding",
                "IoT registration",
            ],
            "unsupported": [
                "Packet Tracer service-tab automation for DHCP/DNS/MAIL/FTP/HTTP",
                "wireless AP GUI setup",
                "native IoT device GUI flows",
            ],
        },
        "vlans": [asdict(vlan) for vlan in vlans],
        "devices": devices,
        "links": links,
        "dhcp_pools": [asdict(pool) for pool in pools],
        "acls": [asdict(acl) for acl in acls],
        "server_plan": _build_server_plan(),
        "wireless_plan": wireless_plan,
        "iot_plan": iot_plan,
        "canvas_plan": canvas_plan,
        "runtime_profile": runtime_profile,
        "configs": {
            "CORE-SW1": switches["CORE-SW1"],
            "SRV-SW": switches["SRV-SW"],
            "DIST-A": switches["DIST-A"],
            "DIST-B": switches["DIST-B"],
            "DIST-LIB": switches["DIST-LIB"],
            "DIST-IOT": switches["DIST-IOT"],
            "ACCESS-A1": switches["ACCESS-A1"],
            "ACCESS-B1": switches["ACCESS-B1"],
            "EDGE-R": routers["EDGE-R"],
            "ISP-R": routers["ISP-R"],
            "DHCP-SRV_SERVICE_PLAN": [asdict(pool) for pool in pools],
            "ACL_ATTACHMENTS": acl_commands,
        },
        "runtime_operations": runtime_operations,
        "unsupported_runtime_items": unsupported_runtime,
        "post_execution_manual_steps": [
            "Generate RSA keys on routers and switches to complete SSH setup.",
            "Enable DHCP service on DHCP-SRV and create listed pools.",
            "Enable DNS service on DNS-SRV and add listed records.",
            "Enable HTTP/HTTPS on WEB-SRV and publish NeoCampus portal page.",
            "Enable MAIL service on MAIL-SRV and create listed accounts.",
            "Enable FTP on FTP-SRV and create listed users with required permissions.",
            "Enable IoT registration service on IOT-SRV and register listed IoT devices.",
            "Place AP-STUDENT and AP-GUEST, assign SSIDs, WPA2 keys, and VLAN uplinks.",
            "Associate guest and student wireless clients to correct SSIDs.",
        ],
    }


def _build_devices(server_hosts: list[dict[str, Any]], end_hosts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    devices = [
        {"name": "ISP-R", "model": "2911", "x": 120, "y": 80, "supported_runtime": True, "role": "isp_router"},
        {"name": "EDGE-R", "model": "2911", "x": 300, "y": 80, "supported_runtime": True, "role": "edge_router"},
        {"name": "CORE-SW1", "model": "3560", "x": 500, "y": 80, "supported_runtime": True, "role": "core_switch"},
        {"name": "SRV-SW", "model": "2960-24TT", "x": 500, "y": 220, "supported_runtime": True, "role": "distribution_switch"},
        {"name": "DIST-A", "model": "2960-24TT", "x": 320, "y": 220, "supported_runtime": True, "role": "distribution_switch"},
        {"name": "DIST-B", "model": "2960-24TT", "x": 410, "y": 220, "supported_runtime": True, "role": "distribution_switch"},
        {"name": "DIST-LIB", "model": "2960-24TT", "x": 620, "y": 220, "supported_runtime": True, "role": "distribution_switch"},
        {"name": "DIST-IOT", "model": "2960-24TT", "x": 720, "y": 220, "supported_runtime": True, "role": "distribution_switch"},
        {"name": "ACCESS-A1", "model": "2960-24TT", "x": 320, "y": 360, "supported_runtime": True, "role": "access_switch"},
        {"name": "ACCESS-B1", "model": "2960-24TT", "x": 410, "y": 360, "supported_runtime": True, "role": "access_switch"},
    ]
    server_coords = [(380, 520), (450, 520), (520, 520), (590, 520), (660, 520), (730, 520), (120, 220)]
    for host, (x, y) in zip(server_hosts, server_coords):
        devices.append({"name": host["name"], "model": host["model"], "x": x, "y": y, "supported_runtime": True, "role": "server"})
    host_coords = [
        (230, 520), (300, 520), (230, 580), (300, 580), (350, 640), (420, 640), (490, 640), (560, 640),
        (350, 700), (420, 700), (490, 700), (560, 700), (650, 640), (720, 640), (790, 580), (790, 640),
    ]
    for host, (x, y) in zip(end_hosts, host_coords):
        devices.append({"name": host["name"], "model": host["model"], "x": x, "y": y, "supported_runtime": True, "role": "end_host", "vlan_id": host["vlan"]})
    return devices


def _build_links() -> list[dict[str, Any]]:
    return [
        {"left_device": "ISP-R", "left_model": "2911", "left_port": "GigabitEthernet0/0", "right_device": "EDGE-R", "right_model": "2911", "right_port": "GigabitEthernet0/1", "cable_type": "copper_straight_through"},
        {"left_device": "ISP-R", "left_model": "2911", "left_port": "GigabitEthernet0/2", "right_device": "INET-SRV", "right_model": "Server-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "EDGE-R", "left_model": "2911", "left_port": "GigabitEthernet0/0", "right_device": "CORE-SW1", "right_model": "3560", "right_port": "GigabitEthernet0/1", "cable_type": "copper_straight_through"},
        {"left_device": "CORE-SW1", "left_model": "3560", "left_port": "FastEthernet0/1", "right_device": "SRV-SW", "right_model": "2960-24TT", "right_port": "FastEthernet0/24", "cable_type": "copper_straight_through"},
        {"left_device": "CORE-SW1", "left_model": "3560", "left_port": "FastEthernet0/2", "right_device": "DIST-A", "right_model": "2960-24TT", "right_port": "FastEthernet0/24", "cable_type": "copper_straight_through"},
        {"left_device": "CORE-SW1", "left_model": "3560", "left_port": "FastEthernet0/3", "right_device": "DIST-B", "right_model": "2960-24TT", "right_port": "FastEthernet0/24", "cable_type": "copper_straight_through"},
        {"left_device": "CORE-SW1", "left_model": "3560", "left_port": "FastEthernet0/4", "right_device": "DIST-LIB", "right_model": "2960-24TT", "right_port": "FastEthernet0/24", "cable_type": "copper_straight_through"},
        {"left_device": "CORE-SW1", "left_model": "3560", "left_port": "FastEthernet0/5", "right_device": "DIST-IOT", "right_model": "2960-24TT", "right_port": "FastEthernet0/24", "cable_type": "copper_straight_through"},
        {"left_device": "DIST-A", "left_model": "2960-24TT", "left_port": "GigabitEthernet0/1", "right_device": "ACCESS-A1", "right_model": "2960-24TT", "right_port": "GigabitEthernet0/1", "cable_type": "copper_straight_through"},
        {"left_device": "DIST-B", "left_model": "2960-24TT", "left_port": "GigabitEthernet0/1", "right_device": "ACCESS-B1", "right_model": "2960-24TT", "right_port": "GigabitEthernet0/1", "cable_type": "copper_straight_through"},
        {"left_device": "SRV-SW", "left_model": "2960-24TT", "left_port": "FastEthernet0/1", "right_device": "DHCP-SRV", "right_model": "Server-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "SRV-SW", "left_model": "2960-24TT", "left_port": "FastEthernet0/2", "right_device": "DNS-SRV", "right_model": "Server-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "SRV-SW", "left_model": "2960-24TT", "left_port": "FastEthernet0/3", "right_device": "MAIL-SRV", "right_model": "Server-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "SRV-SW", "left_model": "2960-24TT", "left_port": "FastEthernet0/4", "right_device": "WEB-SRV", "right_model": "Server-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "SRV-SW", "left_model": "2960-24TT", "left_port": "FastEthernet0/5", "right_device": "FTP-SRV", "right_model": "Server-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "SRV-SW", "left_model": "2960-24TT", "left_port": "FastEthernet0/6", "right_device": "IOT-SRV", "right_model": "Server-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-A1", "left_model": "2960-24TT", "left_port": "FastEthernet0/1", "right_device": "ADMIN-PC1", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-A1", "left_model": "2960-24TT", "left_port": "FastEthernet0/2", "right_device": "ADMIN-PC2", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-A1", "left_model": "2960-24TT", "left_port": "FastEthernet0/3", "right_device": "PROF-PC1", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-A1", "left_model": "2960-24TT", "left_port": "FastEthernet0/4", "right_device": "PROF-PC2", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-A1", "left_model": "2960-24TT", "left_port": "FastEthernet0/5", "right_device": "STUD-PC1", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-A1", "left_model": "2960-24TT", "left_port": "FastEthernet0/6", "right_device": "STUD-PC2", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-B1", "left_model": "2960-24TT", "left_port": "FastEthernet0/1", "right_device": "STUD-PC3", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-B1", "left_model": "2960-24TT", "left_port": "FastEthernet0/2", "right_device": "STUD-PC4", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-B1", "left_model": "2960-24TT", "left_port": "FastEthernet0/3", "right_device": "LAB-PC1", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-B1", "left_model": "2960-24TT", "left_port": "FastEthernet0/4", "right_device": "LAB-PC2", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-B1", "left_model": "2960-24TT", "left_port": "FastEthernet0/5", "right_device": "LAB-PC3", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "ACCESS-B1", "left_model": "2960-24TT", "left_port": "FastEthernet0/6", "right_device": "LAB-PC4", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "DIST-LIB", "left_model": "2960-24TT", "left_port": "FastEthernet0/1", "right_device": "LIB-PC1", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "DIST-LIB", "left_model": "2960-24TT", "left_port": "FastEthernet0/2", "right_device": "LIB-PC2", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "DIST-LIB", "left_model": "2960-24TT", "left_port": "FastEthernet0/3", "right_device": "GUEST-PC1", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "DIST-IOT", "left_model": "2960-24TT", "left_port": "FastEthernet0/1", "right_device": "MGMT-PC1", "right_model": "PC-PT", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
    ]


def _build_switch_configs(vlans: list[VLANSpec]) -> dict[str, list[str]]:
    mgmt_vlan = 90
    allowed = [10, 20, 30, 40, 50, 60, 70, 80, 90, 99]
    commands = {
        "CORE-SW1": _build_core_switch_config(vlans),
        "SRV-SW": _build_l2_switch_config(
            "SRV-SW",
            vlans,
            [AccessPortSpec(f"FastEthernet0/{idx}", 50, name) for idx, name in enumerate(["DHCP-SRV", "DNS-SRV", "MAIL-SRV", "WEB-SRV", "FTP-SRV", "IOT-SRV"], start=1)],
            [TrunkPortSpec("FastEthernet0/24", allowed, 99, "TRUNK_TO_CORE")],
            "10.10.90.10",
            mgmt_vlan,
        ),
        "DIST-A": _build_l2_switch_config(
            "DIST-A",
            vlans,
            [],
            [
                TrunkPortSpec("FastEthernet0/24", allowed, 99, "TRUNK_TO_CORE"),
                TrunkPortSpec("GigabitEthernet0/1", allowed, 99, "TRUNK_TO_ACCESS_A1"),
            ],
            "10.10.90.11",
            mgmt_vlan,
        ),
        "DIST-B": _build_l2_switch_config(
            "DIST-B",
            vlans,
            [],
            [
                TrunkPortSpec("FastEthernet0/24", allowed, 99, "TRUNK_TO_CORE"),
                TrunkPortSpec("GigabitEthernet0/1", allowed, 99, "TRUNK_TO_ACCESS_B1"),
            ],
            "10.10.90.12",
            mgmt_vlan,
        ),
        "DIST-LIB": _build_l2_switch_config(
            "DIST-LIB",
            vlans,
            [
                AccessPortSpec("FastEthernet0/1", 60, "LIB-PC1"),
                AccessPortSpec("FastEthernet0/2", 60, "LIB-PC2"),
                AccessPortSpec("FastEthernet0/3", 80, "GUEST-PC1"),
            ],
            [TrunkPortSpec("FastEthernet0/24", allowed, 99, "TRUNK_TO_CORE")],
            "10.10.90.13",
            mgmt_vlan,
        ),
        "DIST-IOT": _build_l2_switch_config(
            "DIST-IOT",
            vlans,
            [AccessPortSpec("FastEthernet0/1", 90, "MGMT-PC1")],
            [TrunkPortSpec("FastEthernet0/24", allowed, 99, "TRUNK_TO_CORE")],
            "10.10.90.14",
            mgmt_vlan,
        ),
        "ACCESS-A1": _build_l2_switch_config(
            "ACCESS-A1",
            vlans,
            [
                AccessPortSpec("FastEthernet0/1", 10, "ADMIN-PC1"),
                AccessPortSpec("FastEthernet0/2", 10, "ADMIN-PC2"),
                AccessPortSpec("FastEthernet0/3", 20, "PROF-PC1"),
                AccessPortSpec("FastEthernet0/4", 20, "PROF-PC2"),
                AccessPortSpec("FastEthernet0/5", 30, "STUD-PC1"),
                AccessPortSpec("FastEthernet0/6", 30, "STUD-PC2"),
            ],
            [TrunkPortSpec("GigabitEthernet0/1", allowed, 99, "TRUNK_TO_DIST_A")],
            "10.10.90.15",
            mgmt_vlan,
        ),
        "ACCESS-B1": _build_l2_switch_config(
            "ACCESS-B1",
            vlans,
            [
                AccessPortSpec("FastEthernet0/1", 30, "STUD-PC3"),
                AccessPortSpec("FastEthernet0/2", 30, "STUD-PC4"),
                AccessPortSpec("FastEthernet0/3", 40, "LAB-PC1"),
                AccessPortSpec("FastEthernet0/4", 40, "LAB-PC2"),
                AccessPortSpec("FastEthernet0/5", 40, "LAB-PC3"),
                AccessPortSpec("FastEthernet0/6", 40, "LAB-PC4"),
            ],
            [TrunkPortSpec("GigabitEthernet0/1", allowed, 99, "TRUNK_TO_DIST_B")],
            "10.10.90.16",
            mgmt_vlan,
        ),
    }
    return commands


def _build_core_switch_config(vlans: list[VLANSpec]) -> list[str]:
    commands = ["enable", "configure terminal", "hostname CORE-SW1", "ip routing"]
    commands.extend(_build_ssh_baseline("CORE-SW1"))
    for vlan in vlans:
        commands.extend([f"vlan {vlan.vlan_id}", f"name {vlan.name}", "exit"])
    for vlan in vlans:
        if vlan.vlan_id == 99:
            continue
        commands.extend([f"interface vlan {vlan.vlan_id}", f"ip address {vlan.gateway} {vlan.subnet_mask}"])
        if vlan.vlan_id not in {50, 90}:
            commands.append("ip helper-address 10.10.50.10")
        commands.extend(["no shutdown", "exit"])
    for idx, target in enumerate(["SRV-SW", "DIST-A", "DIST-B", "DIST-LIB", "DIST-IOT"], start=1):
        commands.extend([
            f"interface FastEthernet0/{idx}",
            f"description TRUNK_TO_{target}",
            "switchport mode trunk",
            "switchport trunk native vlan 99",
            "switchport trunk allowed vlan 10,20,30,40,50,60,70,80,90,99",
            "no shutdown",
            "exit",
        ])
    commands.extend([
        "interface GigabitEthernet0/1",
        "description LINK_TO_EDGE_R",
        "no switchport",
        "ip address 10.10.255.1 255.255.255.252",
        "no shutdown",
        "exit",
        "ip route 0.0.0.0 0.0.0.0 10.10.255.2",
        "end",
        "write memory",
    ])
    return commands


def _build_l2_switch_config(
    hostname: str,
    vlans: list[VLANSpec],
    access_ports: list[AccessPortSpec],
    trunk_ports: list[TrunkPortSpec],
    management_ip: str,
    management_vlan_id: int,
) -> list[str]:
    commands = ["enable", "configure terminal", f"hostname {hostname}"]
    commands.extend(_build_ssh_baseline(hostname))
    for vlan in vlans:
        commands.extend([f"vlan {vlan.vlan_id}", f"name {vlan.name}", "exit"])
    for port in access_ports:
        commands.extend([
            f"interface {port.interface_name}",
            f"description {port.description}",
            "switchport mode access",
            f"switchport access vlan {port.vlan_id}",
            "spanning-tree portfast",
            "spanning-tree bpduguard enable",
            "no shutdown",
            "exit",
        ])
    for trunk in trunk_ports:
        commands.extend([
            f"interface {trunk.interface_name}",
            f"description {trunk.description}",
            "switchport mode trunk",
            f"switchport trunk native vlan {trunk.native_vlan}",
            f"switchport trunk allowed vlan {','.join(str(vlan) for vlan in trunk.allowed_vlans)}",
            "no shutdown",
            "exit",
        ])
    commands.extend([
        f"interface vlan {management_vlan_id}",
        f"ip address {management_ip} 255.255.255.0",
        "no shutdown",
        "exit",
        "ip default-gateway 10.10.90.1",
        "end",
        "write memory",
    ])
    return commands


def _build_router_configs() -> dict[str, list[str]]:
    edge = [
        "enable",
        "configure terminal",
        "hostname EDGE-R",
        *_build_ssh_baseline("EDGE-R"),
        "interface GigabitEthernet0/0",
        "description LINK_TO_CORE",
        "ip address 10.10.255.2 255.255.255.252",
        "ip nat inside",
        "no shutdown",
        "exit",
        "interface GigabitEthernet0/1",
        "description LINK_TO_ISP",
        "ip address 203.0.113.2 255.255.255.252",
        "ip nat outside",
        "no shutdown",
        "exit",
        "ip route 0.0.0.0 0.0.0.0 203.0.113.1",
        "access-list 1 permit 10.10.0.0 0.0.255.255",
        "ip nat inside source list 1 interface GigabitEthernet0/1 overload",
        "end",
        "write memory",
    ]
    isp = [
        "enable",
        "configure terminal",
        "hostname ISP-R",
        *_build_ssh_baseline("ISP-R"),
        "interface GigabitEthernet0/0",
        "description LINK_TO_EDGE",
        "ip address 203.0.113.1 255.255.255.252",
        "no shutdown",
        "exit",
        "interface GigabitEthernet0/2",
        "description INTERNET_SERVER_NET",
        "ip address 198.51.100.1 255.255.255.0",
        "no shutdown",
        "exit",
        "ip route 10.10.0.0 255.255.0.0 203.0.113.2",
        "end",
        "write memory",
    ]
    return {"EDGE-R": edge, "ISP-R": isp}


def _build_ssh_baseline(hostname: str) -> list[str]:
    return [
        "ip domain-name neocampus.edu",
        "username netadmin privilege 15 secret NetAdmin123",
        "line vty 0 4",
        "login local",
        "transport input ssh",
        "exit",
    ]


def _build_dhcp_pools() -> list[DHCPPoolSpec]:
    pools = []
    for vlan_id, name in [(10, "ADMIN"), (20, "FACULTY"), (30, "STUDENTS"), (40, "LABS"), (60, "LIBRARY"), (70, "IOT"), (80, "GUEST")]:
        pools.append(
            DHCPPoolSpec(
                name=f"{name}_POOL",
                network=f"10.10.{vlan_id}.0",
                subnet_mask="255.255.255.0",
                default_router=f"10.10.{vlan_id}.1",
                dns_server="10.10.50.11",
                domain_name="neocampus.edu",
                excluded_ranges=[(f"10.10.{vlan_id}.1", f"10.10.{vlan_id}.50")],
            )
        )
    return pools


def _build_acl_specs() -> list[ACLSpec]:
    guest_wc = wildcard_from_subnet_mask("255.255.0.0")
    local_wc = wildcard_from_subnet_mask("255.255.255.0")
    return [
        ACLSpec(
            name="GUEST-IN",
            acl_type="extended",
            rules=[
                ACLRuleSpec(action="permit", protocol="udp", source="any", source_operator="eq", source_port="bootpc", destination="any", destination_operator="eq", destination_port="bootps"),
                ACLRuleSpec(action="permit", protocol="udp", source="any", destination="10.10.50.11", destination_operator="eq", destination_port="domain"),
                ACLRuleSpec(action="permit", protocol="tcp", source="any", destination="10.10.50.11", destination_operator="eq", destination_port="domain"),
                ACLRuleSpec(action="deny", protocol="ip", source="any", destination="10.10.0.0", destination_wildcard=guest_wc),
                ACLRuleSpec(action="permit", protocol="ip", source="any", destination="any"),
            ],
            applications=[ACLApplicationSpec("Vlan80", "in")],
        ),
        ACLSpec(
            name="STUDENTS-IN",
            acl_type="extended",
            rules=[
                ACLRuleSpec(action="permit", protocol="udp", source="any", destination="10.10.50.11", destination_operator="eq", destination_port="domain"),
                ACLRuleSpec(action="permit", protocol="tcp", source="any", destination="10.10.50.13", destination_operator="eq", destination_port="80"),
                ACLRuleSpec(action="permit", protocol="tcp", source="any", destination="10.10.50.13", destination_operator="eq", destination_port="443"),
                ACLRuleSpec(action="permit", protocol="tcp", source="any", destination="10.10.50.12", destination_operator="eq", destination_port="25"),
                ACLRuleSpec(action="permit", protocol="tcp", source="any", destination="10.10.50.12", destination_operator="eq", destination_port="110"),
                ACLRuleSpec(action="permit", protocol="tcp", source="any", destination="10.10.50.14", destination_operator="eq", destination_port="21"),
                ACLRuleSpec(action="deny", protocol="ip", source="any", destination="10.10.10.0", destination_wildcard=local_wc),
                ACLRuleSpec(action="deny", protocol="ip", source="any", destination="10.10.90.0", destination_wildcard=local_wc),
                ACLRuleSpec(action="permit", protocol="ip", source="any", destination="any"),
            ],
            applications=[ACLApplicationSpec("Vlan30", "in")],
        ),
        ACLSpec(
            name="IOT-IN",
            acl_type="extended",
            rules=[
                ACLRuleSpec(action="permit", protocol="udp", source="any", destination="10.10.50.11", destination_operator="eq", destination_port="domain"),
                ACLRuleSpec(action="permit", protocol="tcp", source="any", destination="10.10.50.15", destination_operator="eq", destination_port="80"),
                ACLRuleSpec(action="permit", protocol="tcp", source="any", destination="10.10.50.15", destination_operator="eq", destination_port="443"),
                ACLRuleSpec(action="deny", protocol="ip", source="any", destination="10.10.0.0", destination_wildcard=guest_wc),
                ACLRuleSpec(action="deny", protocol="ip", source="any", destination="any"),
            ],
            applications=[ACLApplicationSpec("Vlan70", "in")],
        ),
    ]


def _build_server_plan() -> dict[str, Any]:
    return {
        "dns_records": [
            {"name": "neocampus.edu", "ip": "10.10.50.13"},
            {"name": "www.neocampus.edu", "ip": "10.10.50.13"},
            {"name": "lms.neocampus.edu", "ip": "10.10.50.13"},
            {"name": "mail.neocampus.edu", "ip": "10.10.50.12"},
            {"name": "ftp.neocampus.edu", "ip": "10.10.50.14"},
            {"name": "iot.neocampus.edu", "ip": "10.10.50.15"},
            {"name": "dhcp.neocampus.edu", "ip": "10.10.50.10"},
        ],
        "mail_accounts": [
            {"user": "admin1", "password": "Admin123"},
            {"user": "professor1", "password": "Prof123"},
            {"user": "student1", "password": "Student123"},
            {"user": "labtech1", "password": "Lab123"},
            {"user": "library1", "password": "Library123"},
        ],
        "ftp_users": [
            {"user": "adminftp", "password": "Admin123", "permission": "Read/Write"},
            {"user": "professorftp", "password": "Prof123", "permission": "Read/Write"},
            {"user": "studentftp", "password": "Student123", "permission": "Read Only"},
            {"user": "labftp", "password": "Lab123", "permission": "Read/Write"},
        ],
        "iot_registration": {"username": "iotadmin", "password": "IoT123"},
        "web_page": [
            "<h1>NeoCampus University</h1>",
            "<p>Welcome to the official university network portal.</p>",
            "<p>Available services: LMS, Email, FTP, IoT Smart Campus Dashboard.</p>",
        ],
        "internet_test_page": [
            "<h1>External Internet Test Server</h1>",
            "<p>If you can see this page, NAT and routing are working.</p>",
        ],
    }


def _build_wireless_plan() -> dict[str, Any]:
    return {
        "ssids": [
            {"ssid": "NeoCampus-Students", "vlan_id": 30, "security": "WPA2-PSK", "password": "StudentWiFi123"},
            {"ssid": "NeoCampus-Guest", "vlan_id": 80, "security": "WPA2-PSK", "password": "GuestWiFi123"},
        ],
        "access_points": [
            {"name": "AP-STUDENT", "vlan_id": 30, "switch_name": "ACCESS-B1", "switch_port": "FastEthernet0/7", "x": 610, "y": 370},
            {"name": "AP-GUEST", "vlan_id": 80, "switch_name": "DIST-LIB", "switch_port": "FastEthernet0/4", "x": 780, "y": 370},
        ],
        "clients": [
            {"name": "STUD-PHONE1", "ssid": "NeoCampus-Students", "password": "StudentWiFi123", "x": 610, "y": 640},
            {"name": "GUEST-PHONE1", "ssid": "NeoCampus-Guest", "password": "GuestWiFi123", "x": 790, "y": 700},
            {"name": "IOT-TABLET1", "ssid": "NeoCampus-Students", "password": "StudentWiFi123", "x": 730, "y": 640},
            {"name": "IOT-TABLET2", "ssid": "NeoCampus-Guest", "password": "GuestWiFi123", "x": 730, "y": 700},
        ],
    }


def _build_iot_plan() -> dict[str, Any]:
    return {
        "server": {"hostname": "iot.neocampus.edu", "ip": "10.10.50.15"},
        "allowed_management_vlans": [10, 90],
        "blocked_user_vlans": [30, 80],
        "devices": [
            {"name": "IOT-DOOR-A101", "type": "Smart Door", "x": 900, "y": 470},
            {"name": "IOT-LIGHT-LAB1", "type": "Smart Light", "x": 950, "y": 470},
            {"name": "IOT-SMOKE-LAB1", "type": "Smoke Detector", "x": 1000, "y": 470},
            {"name": "IOT-TEMP-DC1", "type": "Temperature Sensor", "x": 1050, "y": 470},
            {"name": "IOT-CAM-LIB1", "type": "Camera", "x": 900, "y": 530},
            {"name": "IOT-MOTION-HALL1", "type": "Motion Sensor", "x": 950, "y": 530},
            {"name": "IOT-SPRINKLER-GARDEN1", "type": "Sprinkler", "x": 1000, "y": 530},
            {"name": "IOT-FAN-LAB1", "type": "Smart Fan", "x": 1050, "y": 530},
        ],
    }


def _build_canvas_plan() -> dict[str, Any]:
    return {
        "areas": [
            {"name": "Internet / ISP Area", "layer": 901, "start_x": 40, "start_y": 20, "end_x": 240, "end_y": 280, "color": [90, 116, 140], "note_x": 55, "note_y": 35},
            {"name": "Edge Security Area", "layer": 902, "start_x": 245, "start_y": 20, "end_x": 410, "end_y": 280, "color": [181, 103, 70], "note_x": 260, "note_y": 35},
            {"name": "Core Layer", "layer": 903, "start_x": 420, "start_y": 20, "end_x": 600, "end_y": 180, "color": [65, 118, 82], "note_x": 435, "note_y": 35},
            {"name": "Server Farm - VLAN 50", "layer": 904, "start_x": 330, "start_y": 430, "end_x": 780, "end_y": 620, "color": [73, 84, 115], "note_x": 345, "note_y": 445},
            {"name": "Administration - VLAN 10", "layer": 905, "start_x": 170, "start_y": 470, "end_x": 330, "end_y": 570, "color": [140, 99, 55], "note_x": 180, "note_y": 485},
            {"name": "Faculty - VLAN 20", "layer": 906, "start_x": 170, "start_y": 570, "end_x": 330, "end_y": 670, "color": [89, 104, 163], "note_x": 180, "note_y": 585},
            {"name": "Students - VLAN 30", "layer": 907, "start_x": 330, "start_y": 610, "end_x": 610, "end_y": 690, "color": [72, 126, 112], "note_x": 345, "note_y": 625},
            {"name": "Laboratories - VLAN 40", "layer": 908, "start_x": 330, "start_y": 690, "end_x": 610, "end_y": 760, "color": [155, 80, 80], "note_x": 345, "note_y": 705},
            {"name": "Library - VLAN 60", "layer": 909, "start_x": 620, "start_y": 610, "end_x": 770, "end_y": 690, "color": [112, 112, 64], "note_x": 630, "note_y": 625},
            {"name": "IoT Smart Campus - VLAN 70", "layer": 910, "start_x": 820, "start_y": 420, "end_x": 1120, "end_y": 620, "color": [75, 102, 140], "note_x": 835, "note_y": 435},
            {"name": "Guest Wireless - VLAN 80", "layer": 911, "start_x": 770, "start_y": 610, "end_x": 940, "end_y": 760, "color": [99, 72, 120], "note_x": 785, "note_y": 625},
            {"name": "Management - VLAN 90", "layer": 912, "start_x": 770, "start_y": 520, "end_x": 940, "end_y": 600, "color": [96, 96, 96], "note_x": 785, "note_y": 535},
        ]
    }


def _build_runtime_profile(
    vlans: list[VLANSpec],
    pools: list[DHCPPoolSpec],
    wireless_plan: dict[str, Any],
    iot_plan: dict[str, Any],
    canvas_plan: dict[str, Any],
) -> dict[str, Any]:
    return {
        "name": "neocampus_university_infrastructure",
        "domain": "neocampus.edu",
        "vlans": [
            {
                "vlan_id": vlan.vlan_id,
                "name": vlan.name,
                "area_name": {
                    10: "Administration",
                    20: "Faculty",
                    30: "Students",
                    40: "Laboratories",
                    50: "Server Farm - VLAN 50",
                    60: "Library",
                    70: "IoT Smart Campus - VLAN 70",
                    80: "Guest Wireless - VLAN 80",
                    90: "Management - VLAN 90",
                    99: "Native Blackhole",
                }[vlan.vlan_id],
                "network": vlan.network,
                "cidr": f"{vlan.network}/24" if vlan.vlan_id != 99 else "0.0.0.0/32",
                "subnet_mask": vlan.subnet_mask,
                "gateway": vlan.gateway,
                "dhcp_pool": {
                    10: "ADMIN_POOL",
                    20: "FACULTY_POOL",
                    30: "STUDENTS_POOL",
                    40: "LABS_POOL",
                    50: None,
                    60: "LIBRARY_POOL",
                    70: "IOT_POOL",
                    80: "GUEST_POOL",
                    90: None,
                    99: None,
                }[vlan.vlan_id],
                "purpose": {
                    10: "Administrative staff systems",
                    20: "Faculty desktops and teaching staff",
                    30: "Student wired and wireless clients",
                    40: "Laboratory endpoints",
                    50: "Centralized campus services",
                    60: "Library computers and resources",
                    70: "IoT sensors and smart devices",
                    80: "Guest wireless access",
                    90: "Management interfaces",
                    99: "Unused native VLAN",
                }[vlan.vlan_id],
                "restrictions": {
                    10: ["Restricted from Guest VLAN"],
                    20: ["Restricted from Guest VLAN"],
                    30: ["Blocked: Admin VLAN", "Blocked: Management VLAN"],
                    40: ["No direct Admin VLAN access"],
                    50: ["Static infrastructure only"],
                    60: ["No direct Management VLAN access"],
                    70: ["Blocked from user VLANs except service access"],
                    80: ["Internet-only intent", "Blocked from internal VLANs"],
                    90: ["Restricted to admins"],
                    99: ["No host assignment"],
                }[vlan.vlan_id],
            }
            for vlan in vlans
        ],
        "servers": {
            "dhcp": {
                "device_name": "DHCP-SRV",
                "dns_server": "10.10.50.11",
                "pools": [
                    {
                        "name": pool.name,
                        "network": pool.network,
                        "subnet_mask": pool.subnet_mask,
                        "gateway": pool.default_router,
                        "dns_server": pool.dns_server,
                        "start_ip": pool.network.rsplit(".", 1)[0] + ".100",
                        "end_ip": pool.network.rsplit(".", 1)[0] + ".240",
                        "max_users": 141,
                    }
                    for pool in pools
                ],
            },
            "dns": {"device_name": "DNS-SRV", "records": [[item["name"], item["ip"]] for item in _build_server_plan()["dns_records"]]},
            "mail": {
                "device_name": "MAIL-SRV",
                "domain": "neocampus.edu",
                "users": [[item["user"], item["password"]] for item in _build_server_plan()["mail_accounts"]],
                "sample_client": {
                    "device_name": "ADMIN-PC1",
                    "user": "admin1",
                    "password": "Admin123",
                    "mail_id": "admin1@neocampus.edu",
                    "smtp_server": "mail.neocampus.edu",
                    "pop3_server": "mail.neocampus.edu",
                },
            },
            "web": {
                "device_name": "WEB-SRV",
                "http_page_path": "/index.html",
                "http_content": "\n".join(_build_server_plan()["web_page"]),
            },
            "ftp": {
                "device_name": "FTP-SRV",
                "users": [
                    ["adminftp", "Admin123", "RWLDN"],
                    ["professorftp", "Prof123", "RWLDN"],
                    ["studentftp", "Student123", "RL"],
                    ["labftp", "Lab123", "RWLDN"],
                ],
            },
            "iot": {
                "device_name": "IOT-SRV",
                "registration_server": iot_plan["server"]["hostname"],
                "registration_ip": iot_plan["server"]["ip"],
                "account": _build_server_plan()["iot_registration"],
            },
        },
        "wireless": {
            "access_points": [
                {
                    "name": item["name"],
                    "ssid": wireless_plan["ssids"][0]["ssid"] if item["name"] == "AP-STUDENT" else wireless_plan["ssids"][1]["ssid"],
                    "vlan_id": item["vlan_id"],
                    "security": "WPA2-PSK",
                    "password": wireless_plan["ssids"][0]["password"] if item["name"] == "AP-STUDENT" else wireless_plan["ssids"][1]["password"],
                    "switch_name": item["switch_name"],
                    "switch_port": item["switch_port"],
                    "x": item["x"],
                    "y": item["y"],
                    "candidate_type_codes": [7, 31, 33, 44],
                    "candidate_models": ["Access Point-PT", "PT-AP", "AccessPoint-PT", "CiscoAccessPoint-PT"],
                }
                for item in wireless_plan["access_points"]
            ],
            "clients": [
                {
                    "name": item["name"],
                    "preferred_ssid": item["ssid"],
                    "password": item["password"],
                    "x": item["x"],
                    "y": item["y"],
                    "candidate_type_codes": [19, 20, 21] if "PHONE" in item["name"] else [18, 19],
                    "candidate_models": ["Smartphone", "PDA", "Wireless End Device"] if "PHONE" in item["name"] else ["Tablet PC", "TabletPC", "Tablet-PT", "Tablet"],
                }
                for item in wireless_plan["clients"]
            ],
        },
        "iot_devices": [
            {
                "name": item["name"],
                "kind": item["type"],
                "x": item["x"],
                "y": item["y"],
                "candidate_type_codes": [27, 28, 36, 38],
                "candidate_models": [item["type"], item["type"].replace("Smart ", ""), item["type"].replace(" Detector", "")],
            }
            for item in iot_plan["devices"]
        ],
        "canvas": canvas_plan,
    }


def _build_runtime_operations(
    devices: list[dict[str, Any]],
    links: list[dict[str, Any]],
    server_hosts: list[dict[str, Any]],
    end_hosts: list[dict[str, Any]],
    switches: dict[str, list[str]],
    routers: dict[str, list[str]],
    acl_commands: list[str],
) -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = []
    for device in devices:
        if device["supported_runtime"] is not True:
            continue
        operations.append({
            "kind": "add_device",
            "arguments": {
                "device_model": device["model"],
                "device_name": device["name"],
                "x": device["x"],
                "y": device["y"],
            },
        })
    for link in links:
        operations.append({"kind": "connect_devices", "arguments": link | {"auto_activate": True}})
    cli_targets = ["CORE-SW1", "SRV-SW", "DIST-A", "DIST-B", "DIST-LIB", "DIST-IOT", "ACCESS-A1", "ACCESS-B1", "EDGE-R", "ISP-R"]
    for target in cli_targets:
        commands = switches.get(target) or routers.get(target)
        if commands is None:
            continue
        operations.append({
            "kind": "send_cli_commands",
            "arguments": {
                "device": target,
                "device_model": "3560" if target == "CORE-SW1" else ("2911" if target.endswith("-R") else "2960-24TT"),
                "mode": "config",
                "commands": commands[3:-2] if commands[:3] == ["enable", "configure terminal", f"hostname {target}"] else commands,
            },
        })
    operations.append({
        "kind": "send_cli_commands",
        "arguments": {
            "device": "CORE-SW1",
            "device_model": "3560",
            "mode": "config",
            "commands": acl_commands[2:-2],
        },
    })
    for host in server_hosts:
        gateway = "198.51.100.1" if host["name"] == "INET-SRV" else "10.10.50.1"
        mask = "255.255.255.0"
        dns = "198.51.100.10" if host["name"] == "INET-SRV" else "10.10.50.11"
        operations.append({
            "kind": "configure_pc_ip",
            "arguments": {
                "device_name": host["name"],
                "device_model": host["model"],
                "port": "FastEthernet0",
                "ip_address": host["ip"],
                "subnet_mask": mask,
                "default_gateway": gateway,
                "dns_server": dns,
            },
        })
    for host in end_hosts:
        operations.append({
            "kind": "configure_pc_ip",
            "arguments": {
                "device_name": host["name"],
                "device_model": host["model"],
                "port": "FastEthernet0",
                "dhcp": True,
            },
        })
    return operations
