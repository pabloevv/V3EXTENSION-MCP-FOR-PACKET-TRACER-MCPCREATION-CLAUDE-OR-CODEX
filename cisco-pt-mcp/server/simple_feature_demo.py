from __future__ import annotations

from copy import deepcopy
from functools import lru_cache

from .topology_layout import build_topology_layout


_AREA_BLUEPRINTS = [
    {
        "key": "internet",
        "name": "Internet / ISP Area",
        "band": 0,
        "order": 0,
        "columns": 2,
        "min_width": 260,
        "min_height": 210,
        "color": [200, 0, 0],
        "note_lines": ["AREA: Internet / ISP", "EDGE-DEMO 203.0.113.2/30", "ISP-DEMO 203.0.113.1/30", "Loopback 8.8.8.8", "NAT on EDGE-DEMO"],
    },
    {
        "key": "core",
        "name": "Core Demo",
        "band": 0,
        "order": 1,
        "columns": 1,
        "min_width": 220,
        "min_height": 210,
        "color": [0, 70, 160],
        "note_lines": ["AREA: Core Demo", "CORE-DEMO", "Inter-VLAN routing", "Helpers -> 10.20.100.10"],
    },
    {
        "key": "servers",
        "name": "Server Area",
        "band": 0,
        "order": 2,
        "columns": 3,
        "min_width": 470,
        "min_height": 300,
        "color": [255, 140, 0],
    },
    {
        "key": "users",
        "name": "User Area",
        "band": 1,
        "order": 0,
        "columns": 3,
        "min_width": 420,
        "min_height": 270,
        "color": [34, 139, 34],
    },
    {
        "key": "wireless",
        "name": "Wireless Demo",
        "band": 2,
        "order": 0,
        "columns": 3,
        "min_width": 540,
        "min_height": 330,
        "color": [255, 105, 180],
    },
    {
        "key": "iot",
        "name": "IoT Demo",
        "band": 2,
        "order": 1,
        "columns": 2,
        "min_width": 280,
        "min_height": 330,
        "color": [128, 128, 128],
    },
]

_DEVICE_BLUEPRINTS = [
    {"area_key": "internet", "names": ["ISP-DEMO", "EDGE-DEMO"], "model": "2911", "runtime_group": "base"},
    {"area_key": "core", "names": ["CORE-DEMO"], "model": "3560-24PS", "runtime_group": "base"},
    {"area_key": "users", "names": ["SW-USERS"], "model": "2960-24TT", "runtime_group": "base"},
    {"area_key": "servers", "names": ["SW-SRV"], "model": "2960-24TT", "runtime_group": "base"},
    {"area_key": "servers", "names": ["DHCP-SRV", "DNS-SRV", "MAIL-SRV", "WEB-FTP-SRV", "IOT-SRV"], "model": "Server-PT", "runtime_group": "base"},
    {"area_key": "users", "names": ["ADMIN-PC1", "LAB-PC1"], "model": "PC-PT", "runtime_group": "base"},
    {
        "area_key": "wireless",
        "names": ["AP-STAFF"],
        "model": "AccessPoint-PT",
        "runtime_group": "wireless_access_point",
        "ssid": "DEMO-STAFF",
        "password": "StaffCisco123",
        "switch_name": "SW-USERS",
        "switch_port": "FastEthernet0/10",
        "candidate_type_codes": [7],
        "candidate_models": ["AccessPoint-PT"],
    },
    {
        "area_key": "wireless",
        "names": ["AP-GUEST"],
        "model": "AccessPoint-PT",
        "runtime_group": "wireless_access_point",
        "ssid": "DEMO-GUEST",
        "password": "GuestCisco123",
        "switch_name": "SW-USERS",
        "switch_port": "FastEthernet0/11",
        "candidate_type_codes": [7],
        "candidate_models": ["AccessPoint-PT"],
    },
    {
        "area_key": "wireless",
        "names": ["AP-IOT"],
        "model": "AccessPoint-PT",
        "runtime_group": "wireless_access_point",
        "ssid": "DEMO-IOT",
        "password": "IoTCisco123",
        "switch_name": "SW-USERS",
        "switch_port": "FastEthernet0/12",
        "candidate_type_codes": [7],
        "candidate_models": ["AccessPoint-PT"],
    },
    {
        "area_key": "wireless",
        "names": ["STAFF-WIFI-LAP1"],
        "model": "Laptop-PT",
        "runtime_group": "wireless_client",
        "preferred_ssid": "DEMO-STAFF",
        "password": "StaffCisco123",
        "candidate_type_codes": [18],
        "candidate_models": ["Laptop-PT"],
    },
    {
        "area_key": "wireless",
        "names": ["GUEST-WIFI-LAP1"],
        "model": "Laptop-PT",
        "runtime_group": "wireless_client",
        "preferred_ssid": "DEMO-GUEST",
        "password": "GuestCisco123",
        "candidate_type_codes": [18],
        "candidate_models": ["Laptop-PT"],
    },
    {
        "area_key": "iot",
        "names": ["IOT-LIGHT-01"],
        "model": "Smart Light",
        "runtime_group": "iot_device",
        "candidate_type_codes": [28],
        "candidate_models": ["Smart Light"],
    },
    {
        "area_key": "iot",
        "names": ["IOT-DOOR-01"],
        "model": "Smart Door",
        "runtime_group": "iot_device",
        "candidate_type_codes": [28],
        "candidate_models": ["Smart Door"],
    },
]

_LAYOUT_PLANNER = {
    "margin_x": 20,
    "margin_y": 20,
    "area_gap_x": 30,
    "band_gap": 30,
}


@lru_cache(maxsize=1)
def _cached_simple_demo_layout() -> dict:
    return build_topology_layout(
        area_specs=_AREA_BLUEPRINTS,
        device_specs=_DEVICE_BLUEPRINTS,
        planner=_LAYOUT_PLANNER,
    )


def _build_simple_demo_layout() -> dict:
    return deepcopy(_cached_simple_demo_layout())


def _device_records_by_group(layout: dict, runtime_group: str) -> list[dict]:
    return [device for device in layout["devices"] if device.get("runtime_group") == runtime_group]


def _trim_device_record(device: dict) -> dict:
    allowed = {
        "name",
        "model",
        "x",
        "y",
        "ssid",
        "password",
        "preferred_ssid",
        "switch_name",
        "switch_port",
        "candidate_type_codes",
        "candidate_models",
        "layout_device_id",
        "creation_index",
        "slot_index",
        "slot_row",
        "slot_col",
        "area_id",
        "area_key",
        "area_name",
        "runtime_group",
    }
    return {key: deepcopy(value) for key, value in device.items() if key in allowed}


def _build_simple_demo_device_positions() -> dict[str, tuple[int, int]]:
    layout = _build_simple_demo_layout()
    return {device["name"]: (int(device["x"]), int(device["y"])) for device in layout["devices"]}


def _build_base_runtime_devices(layout: dict) -> list[dict]:
    return [_trim_device_record(device) for device in _device_records_by_group(layout, "base")]


def _build_wireless_access_points(layout: dict) -> list[dict]:
    return [_trim_device_record(device) for device in _device_records_by_group(layout, "wireless_access_point")]


def _build_wireless_clients(layout: dict) -> list[dict]:
    return [_trim_device_record(device) for device in _device_records_by_group(layout, "wireless_client")]


def _build_iot_devices(layout: dict) -> list[dict]:
    return [_trim_device_record(device) for device in _device_records_by_group(layout, "iot_device")]


def _build_simple_demo_canvas(layout: dict) -> dict:
    return {"areas": deepcopy(layout["areas"])}


def build_simple_feature_demo_profile() -> dict:
    layout = _build_simple_demo_layout()
    wireless_access_points = _build_wireless_access_points(layout)
    wireless_clients = _build_wireless_clients(layout)
    iot_devices = _build_iot_devices(layout)
    return {
        "name": "simple_feature_demo",
        "domain": "demo.local",
        "layout": {
            "planner": deepcopy(_LAYOUT_PLANNER),
            "area_count": len(layout["areas"]),
            "device_count": len(layout["devices"]),
        },
        "vlans": [
            {
                "vlan_id": 10,
                "name": "ADMIN",
                "area_name": "Admin Area",
                "network": "10.20.10.0",
                "cidr": "10.20.10.0/24",
                "subnet_mask": "255.255.255.0",
                "gateway": "10.20.10.1",
                "dhcp_pool": "ADMIN",
                "dhcp_range": "10.20.10.50 - 10.20.10.150",
                "reserved_ips": "10.20.10.2 - 10.20.10.49",
                "devices": ["SW-USERS", "ADMIN-PC1"],
                "purpose": "Admin wired client",
                "restrictions": ["Full internal access"],
            },
            {
                "vlan_id": 30,
                "name": "LABS",
                "area_name": "Lab Area",
                "network": "10.20.30.0",
                "cidr": "10.20.30.0/24",
                "subnet_mask": "255.255.255.0",
                "gateway": "10.20.30.1",
                "dhcp_pool": "LABS",
                "dhcp_range": "10.20.30.50 - 10.20.30.150",
                "reserved_ips": "10.20.30.2 - 10.20.30.49",
                "devices": ["SW-USERS", "LAB-PC1"],
                "purpose": "Lab wired client",
                "restrictions": ["DNS, WEB, MAIL, FTP allowed"],
            },
            {
                "vlan_id": 60,
                "name": "IOT",
                "area_name": "IoT Demo",
                "network": "10.20.60.0",
                "cidr": "10.20.60.0/24",
                "subnet_mask": "255.255.255.0",
                "gateway": "10.20.60.1",
                "dhcp_pool": "IOT",
                "dhcp_range": "10.20.60.50 - 10.20.60.150",
                "reserved_ips": "10.20.60.2 - 10.20.60.49",
                "devices": ["AP-IOT"],
                "purpose": "IoT wireless segment",
                "restrictions": ["Only DNS and IOT-SRV"],
            },
            {
                "vlan_id": 70,
                "name": "GUEST",
                "area_name": "Guest WiFi",
                "network": "10.20.70.0",
                "cidr": "10.20.70.0/24",
                "subnet_mask": "255.255.255.0",
                "gateway": "10.20.70.1",
                "dhcp_pool": "GUEST",
                "dhcp_range": "10.20.70.50 - 10.20.70.150",
                "reserved_ips": "10.20.70.2 - 10.20.70.49",
                "devices": ["AP-GUEST", "GUEST-WIFI-LAP1"],
                "purpose": "Guest WiFi client",
                "restrictions": ["Internet and WEB/DNS only"],
            },
            {
                "vlan_id": 80,
                "name": "STAFF",
                "area_name": "Staff WiFi",
                "network": "10.20.80.0",
                "cidr": "10.20.80.0/24",
                "subnet_mask": "255.255.255.0",
                "gateway": "10.20.80.1",
                "dhcp_pool": "STAFF",
                "dhcp_range": "10.20.80.50 - 10.20.80.150",
                "reserved_ips": "10.20.80.2 - 10.20.80.49",
                "devices": ["AP-STAFF", "STAFF-WIFI-LAP1"],
                "purpose": "Staff WiFi client",
                "restrictions": ["Internal services allowed"],
            },
            {
                "vlan_id": 100,
                "name": "SERVERS",
                "area_name": "Server Area",
                "network": "10.20.100.0",
                "cidr": "10.20.100.0/24",
                "subnet_mask": "255.255.255.0",
                "gateway": "10.20.100.1",
                "dhcp_pool": None,
                "dhcp_range": "Static only",
                "reserved_ips": "10.20.100.10 - 10.20.100.14",
                "devices": ["SW-SRV", "DHCP-SRV", "DNS-SRV", "MAIL-SRV", "WEB-FTP-SRV", "IOT-SRV"],
                "purpose": "All server services",
                "restrictions": ["Static infrastructure only"],
                "static_ips": [
                    "DHCP-SRV 10.20.100.10",
                    "DNS-SRV 10.20.100.11",
                    "MAIL-SRV 10.20.100.12",
                    "WEB-FTP-SRV 10.20.100.13",
                    "IOT-SRV 10.20.100.14",
                ],
            },
            {
                "vlan_id": 110,
                "name": "MGMT",
                "area_name": "Management",
                "network": "10.20.110.0",
                "cidr": "10.20.110.0/24",
                "subnet_mask": "255.255.255.0",
                "gateway": "10.20.110.1",
                "dhcp_pool": None,
                "dhcp_range": "Static only",
                "reserved_ips": "10.20.110.2 - 10.20.110.4",
                "devices": ["CORE-DEMO 10.20.110.2", "SW-USERS 10.20.110.3", "SW-SRV 10.20.110.4"],
                "purpose": "Switch management",
                "restrictions": ["Admin only"],
            },
            {
                "vlan_id": 999,
                "name": "NATIVE-BLACKHOLE",
                "area_name": "Native Blackhole",
                "network": "No IP",
                "cidr": "No IP",
                "subnet_mask": "No IP",
                "gateway": "No IP",
                "dhcp_pool": None,
                "dhcp_range": "No DHCP",
                "reserved_ips": "Unused trunk native",
                "devices": ["Trunks only"],
                "purpose": "Unused native vlan",
                "restrictions": ["No host assignment"],
            },
        ],
        "servers": {
            "addresses": {
                "DHCP-SRV": "10.20.100.10",
                "DNS-SRV": "10.20.100.11",
                "MAIL-SRV": "10.20.100.12",
                "WEB-FTP-SRV": "10.20.100.13",
                "IOT-SRV": "10.20.100.14",
            },
            "dhcp": {
                "device_name": "DHCP-SRV",
                "dns_server": "10.20.100.11",
                "pools": [
                    {"name": "ADMIN", "network": "10.20.10.0", "subnet_mask": "255.255.255.0", "gateway": "10.20.10.1", "dns_server": "10.20.100.11", "start_ip": "10.20.10.50", "end_ip": "10.20.10.150", "max_users": 101},
                    {"name": "LABS", "network": "10.20.30.0", "subnet_mask": "255.255.255.0", "gateway": "10.20.30.1", "dns_server": "10.20.100.11", "start_ip": "10.20.30.50", "end_ip": "10.20.30.150", "max_users": 101},
                    {"name": "IOT", "network": "10.20.60.0", "subnet_mask": "255.255.255.0", "gateway": "10.20.60.1", "dns_server": "10.20.100.11", "start_ip": "10.20.60.50", "end_ip": "10.20.60.150", "max_users": 101},
                    {"name": "GUEST", "network": "10.20.70.0", "subnet_mask": "255.255.255.0", "gateway": "10.20.70.1", "dns_server": "10.20.100.11", "start_ip": "10.20.70.50", "end_ip": "10.20.70.150", "max_users": 101},
                    {"name": "STAFF", "network": "10.20.80.0", "subnet_mask": "255.255.255.0", "gateway": "10.20.80.1", "dns_server": "10.20.100.11", "start_ip": "10.20.80.50", "end_ip": "10.20.80.150", "max_users": 101},
                ],
            },
            "dns": {
                "device_name": "DNS-SRV",
                "records": [
                    ["www.demo.local", "10.20.100.13"],
                    ["ftp.demo.local", "10.20.100.13"],
                    ["mail.demo.local", "10.20.100.12"],
                    ["iot.demo.local", "10.20.100.14"],
                    ["dns.demo.local", "10.20.100.11"],
                ],
            },
            "mail": {
                "device_name": "MAIL-SRV",
                "domain": "demo.local",
                "users": [["admin", "Cisco123"], ["lab", "Cisco123"]],
                "sample_client": {
                    "device_name": "LAB-PC1",
                    "user": "lab",
                    "password": "Cisco123",
                    "mail_id": "lab@demo.local",
                    "smtp_server": "mail.demo.local",
                    "pop3_server": "mail.demo.local",
                },
            },
            "web": {
                "device_name": "WEB-FTP-SRV",
                "http_page_path": "index.html",
                "expected_text": "Feature Demo",
                "http_content": "<html><body><h1>Feature Demo</h1><p>DNS, Mail, FTP, IoT, Canvas, Wireless.</p></body></html>",
            },
            "ftp": {
                "device_name": "WEB-FTP-SRV",
                "users": [["adminftp", "Cisco123", "RWLDN"], ["labftp", "Cisco123", "RL"]],
            },
            "iot": {
                "device_name": "IOT-SRV",
                "registration_server": "iot.demo.local",
                "registration_ip": "10.20.100.14",
                "account": {"username": "iotadmin", "password": "Cisco123"},
            },
        },
        "wireless": {
            "access_points": wireless_access_points,
            "clients": wireless_clients,
        },
        "iot_devices": iot_devices,
        "canvas": _build_simple_demo_canvas(layout),
        "validation": {
            "required_devices": ["CORE-DEMO", "EDGE-DEMO", "ISP-DEMO", "SW-USERS", "SW-SRV", "DHCP-SRV", "DNS-SRV", "MAIL-SRV", "WEB-FTP-SRV", "IOT-SRV"],
            "dhcp_test": {"device_name": "LAB-PC1", "expected_gateway": "10.20.30.1"},
            "web_test": {"device_name": "LAB-PC1", "url": "http://www.demo.local/index.html", "expected_text": "Feature Demo"},
            "nat_device": "EDGE-DEMO",
            "nat_expect_text": "ip nat inside source list 1 interface GigabitEthernet0/1 overload",
            "acl_device": "CORE-DEMO",
            "acl_expect_texts": ["ip access-group ACL_GUEST in", "ip access-group ACL_IOT in"],
        },
    }


def build_simple_feature_demo_package() -> dict:
    layout = _build_simple_demo_layout()
    profile = build_simple_feature_demo_profile()
    base_runtime_devices = _build_base_runtime_devices(layout)
    runtime_operations = [
        *[
            {
                "kind": "add_device",
                "arguments": {
                    "device_model": device["model"],
                    "device_name": device["name"],
                    "x": device["x"],
                    "y": device["y"],
                },
            }
            for device in base_runtime_devices
        ],
        {"kind": "connect_devices", "arguments": {"left_device": "CORE-DEMO", "left_port": "GigabitEthernet0/1", "right_device": "EDGE-DEMO", "right_port": "GigabitEthernet0/0", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "EDGE-DEMO", "left_port": "GigabitEthernet0/1", "right_device": "ISP-DEMO", "right_port": "GigabitEthernet0/0", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "CORE-DEMO", "left_port": "FastEthernet0/1", "right_device": "SW-USERS", "right_port": "FastEthernet0/24", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "CORE-DEMO", "left_port": "FastEthernet0/2", "right_device": "SW-SRV", "right_port": "FastEthernet0/24", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "SW-SRV", "left_port": "FastEthernet0/1", "right_device": "DHCP-SRV", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "SW-SRV", "left_port": "FastEthernet0/2", "right_device": "DNS-SRV", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "SW-SRV", "left_port": "FastEthernet0/3", "right_device": "MAIL-SRV", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "SW-SRV", "left_port": "FastEthernet0/4", "right_device": "WEB-FTP-SRV", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "SW-SRV", "left_port": "FastEthernet0/5", "right_device": "IOT-SRV", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "SW-USERS", "left_port": "FastEthernet0/1", "right_device": "ADMIN-PC1", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"}},
        {"kind": "connect_devices", "arguments": {"left_device": "SW-USERS", "left_port": "FastEthernet0/2", "right_device": "LAB-PC1", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"}},
        {"kind": "send_cli_commands", "arguments": {"device": "CORE-DEMO", "commands": [
            "enable", "configure terminal", "hostname CORE-DEMO", "no ip domain-lookup", "ip routing",
            "vlan 10", "name ADMIN", "vlan 30", "name LABS", "vlan 60", "name IOT", "vlan 70", "name GUEST", "vlan 80", "name STAFF", "vlan 100", "name SERVERS", "vlan 110", "name MGMT", "vlan 999", "name NATIVE-BLACKHOLE",
            "interface vlan 10", "ip address 10.20.10.1 255.255.255.0", "ip helper-address 10.20.100.10", "no shutdown",
            "interface vlan 30", "ip address 10.20.30.1 255.255.255.0", "ip helper-address 10.20.100.10", "no shutdown",
            "interface vlan 60", "ip address 10.20.60.1 255.255.255.0", "ip helper-address 10.20.100.10", "ip access-group ACL_IOT in", "no shutdown",
            "interface vlan 70", "ip address 10.20.70.1 255.255.255.0", "ip helper-address 10.20.100.10", "ip access-group ACL_GUEST in", "no shutdown",
            "interface vlan 80", "ip address 10.20.80.1 255.255.255.0", "ip helper-address 10.20.100.10", "no shutdown",
            "interface vlan 100", "ip address 10.20.100.1 255.255.255.0", "no shutdown",
            "interface vlan 110", "ip address 10.20.110.1 255.255.255.0", "no shutdown",
            "interface gigabitEthernet 0/1", "no switchport", "ip address 10.20.254.1 255.255.255.252", "no shutdown",
            "interface range fastEthernet 0/1 - 2", "switchport mode trunk", "switchport trunk native vlan 999", "switchport trunk allowed vlan 10,30,60,70,80,100,110,999", "no shutdown",
            "ip access-list extended ACL_GUEST", "permit udp any host 10.20.100.11 eq domain", "permit tcp any host 10.20.100.13 eq 80", "permit tcp any host 10.20.100.13 eq 443", "deny ip any 10.20.0.0 0.0.255.255", "permit ip any any",
            "ip access-list extended ACL_IOT", "permit udp any host 10.20.100.11 eq domain", "permit ip any host 10.20.100.14", "deny ip any 10.20.0.0 0.0.255.255", "permit ip any any",
            "ip route 0.0.0.0 0.0.0.0 10.20.254.2", "end", "write memory"
        ]}},
        {"kind": "send_cli_commands", "arguments": {"device": "EDGE-DEMO", "commands": [
            "enable", "configure terminal", "hostname EDGE-DEMO", "no ip domain-lookup",
            "interface gigabitEthernet 0/0", "ip address 10.20.254.2 255.255.255.252", "ip nat inside", "no shutdown",
            "interface gigabitEthernet 0/1", "ip address 203.0.113.2 255.255.255.252", "ip nat outside", "no shutdown",
            "ip route 10.20.0.0 255.255.0.0 10.20.254.1", "ip route 0.0.0.0 0.0.0.0 203.0.113.1", "access-list 1 permit 10.20.0.0 0.0.255.255", "ip nat inside source list 1 interface gigabitEthernet 0/1 overload", "end", "write memory"
        ]}},
        {"kind": "send_cli_commands", "arguments": {"device": "ISP-DEMO", "commands": [
            "enable", "configure terminal", "hostname ISP-DEMO", "no ip domain-lookup",
            "interface gigabitEthernet 0/0", "ip address 203.0.113.1 255.255.255.252", "no shutdown",
            "interface loopback0", "ip address 8.8.8.8 255.255.255.255",
            "ip route 10.20.0.0 255.255.0.0 203.0.113.2", "end", "write memory"
        ]}},
        {"kind": "send_cli_commands", "arguments": {"device": "SW-USERS", "commands": [
            "enable", "configure terminal", "hostname SW-USERS", "no ip domain-lookup", "vlan 10", "name ADMIN", "vlan 30", "name LABS", "vlan 60", "name IOT", "vlan 70", "name GUEST", "vlan 80", "name STAFF", "vlan 110", "name MGMT", "vlan 999", "name NATIVE-BLACKHOLE",
            "interface fastEthernet 0/24", "switchport mode trunk", "switchport trunk native vlan 999", "switchport trunk allowed vlan 10,30,60,70,80,110,999", "no shutdown",
            "interface fastEthernet 0/1", "switchport mode access", "switchport access vlan 10", "spanning-tree portfast", "no shutdown",
            "interface fastEthernet 0/2", "switchport mode access", "switchport access vlan 30", "spanning-tree portfast", "no shutdown",
            "interface fastEthernet 0/10", "switchport mode access", "switchport access vlan 80", "spanning-tree portfast", "no shutdown",
            "interface fastEthernet 0/11", "switchport mode access", "switchport access vlan 70", "spanning-tree portfast", "no shutdown",
            "interface fastEthernet 0/12", "switchport mode access", "switchport access vlan 60", "spanning-tree portfast", "no shutdown",
            "interface vlan 110", "ip address 10.20.110.3 255.255.255.0", "no shutdown", "ip default-gateway 10.20.110.1", "end", "write memory"
        ]}},
        {"kind": "send_cli_commands", "arguments": {"device": "SW-SRV", "commands": [
            "enable", "configure terminal", "hostname SW-SRV", "no ip domain-lookup", "vlan 100", "name SERVERS", "vlan 110", "name MGMT", "vlan 999", "name NATIVE-BLACKHOLE",
            "interface fastEthernet 0/24", "switchport mode trunk", "switchport trunk native vlan 999", "switchport trunk allowed vlan 100,110,999", "no shutdown",
            "interface range fastEthernet 0/1 - 5", "switchport mode access", "switchport access vlan 100", "spanning-tree portfast", "no shutdown",
            "interface vlan 110", "ip address 10.20.110.4 255.255.255.0", "no shutdown", "ip default-gateway 10.20.110.1", "end", "write memory"
        ]}},
        {"kind": "configure_pc_ip", "arguments": {"device_name": "DHCP-SRV", "port": "FastEthernet0", "ip_address": "10.20.100.10", "subnet_mask": "255.255.255.0", "default_gateway": "10.20.100.1", "dns_server": "10.20.100.11"}},
        {"kind": "configure_pc_ip", "arguments": {"device_name": "DNS-SRV", "port": "FastEthernet0", "ip_address": "10.20.100.11", "subnet_mask": "255.255.255.0", "default_gateway": "10.20.100.1", "dns_server": "10.20.100.11"}},
        {"kind": "configure_pc_ip", "arguments": {"device_name": "MAIL-SRV", "port": "FastEthernet0", "ip_address": "10.20.100.12", "subnet_mask": "255.255.255.0", "default_gateway": "10.20.100.1", "dns_server": "10.20.100.11"}},
        {"kind": "configure_pc_ip", "arguments": {"device_name": "WEB-FTP-SRV", "port": "FastEthernet0", "ip_address": "10.20.100.13", "subnet_mask": "255.255.255.0", "default_gateway": "10.20.100.1", "dns_server": "10.20.100.11"}},
        {"kind": "configure_pc_ip", "arguments": {"device_name": "IOT-SRV", "port": "FastEthernet0", "ip_address": "10.20.100.14", "subnet_mask": "255.255.255.0", "default_gateway": "10.20.100.1", "dns_server": "10.20.100.11"}},
        {"kind": "configure_pc_ip", "arguments": {"device_name": "ADMIN-PC1", "port": "FastEthernet0"}},
        {"kind": "configure_pc_ip", "arguments": {"device_name": "LAB-PC1", "port": "FastEthernet0"}},
    ]
    return {"name": profile["name"], "runtime_profile": profile, "runtime_operations": runtime_operations}
