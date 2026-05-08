from __future__ import annotations

import unittest
from pathlib import Path

from server.catalog import load_catalogs
from server.topology_spec_builder import build_topology_package_from_spec
from server.validation import CatalogValidator


BASE_DIR = Path(__file__).resolve().parents[1]


class TopologySpecBuilderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalogs = load_catalogs(BASE_DIR)
        cls.validator = CatalogValidator(cls.catalogs)

    def test_builds_runtime_from_star_topology(self) -> None:
        spec = {
            "name": "star_lab",
            "areas": [
                {"key": "core", "name": "Core", "band": 0, "order": 0},
                {"key": "users", "name": "Users", "band": 1, "order": 0},
            ],
            "devices": [
                {"area_key": "core", "names": ["SW1"], "model": "2960-24TT", "role_template": "switch", "config": {"vlans": [{"vlan_id": 10, "name": "USERS", "network": "10.1.10.0", "subnet_mask": "255.255.255.0", "gateway": "10.1.10.1"}], "access_ports": [{"target_device": "PC01", "vlan_id": 10}, {"target_device": "PC02", "vlan_id": 10}]}},
                {"area_key": "users", "count": 2, "name_prefix": "PC", "model": "PC-PT", "role_template": "host", "config": {"ip_mode": "dhcp"}},
            ],
            "links": [
                {"topology": "star", "hub": "SW1", "members": ["PC01", "PC02"], "link_type": "copper_straight_through"}
            ],
        }
        package = build_topology_package_from_spec(spec, self.validator)
        add_ops = [step for step in package["runtime_operations"] if step["kind"] == "add_device"]
        link_ops = [step for step in package["runtime_operations"] if step["kind"] == "connect_devices"]
        host_ops = [step for step in package["runtime_operations"] if step["kind"] == "configure_pc_ip"]
        self.assertEqual(len(add_ops), 3)
        self.assertEqual(len(link_ops), 2)
        self.assertEqual(link_ops[0]["arguments"]["left_port"], "FastEthernet0/1")
        self.assertEqual(link_ops[1]["arguments"]["left_port"], "FastEthernet0/2")
        self.assertEqual(host_ops[0]["arguments"]["dhcp"], True)

    def test_builds_cli_templates_for_router_and_l3_switch(self) -> None:
        spec = {
            "name": "routed_lab",
            "areas": [{"key": "core"}, {"key": "edge", "order": 1}],
            "devices": [
                {
                    "area_key": "core",
                    "names": ["CORE1"],
                    "model": "3560",
                    "role_template": "l3_switch",
                    "config": {
                        "vlans": [{"vlan_id": 10, "name": "ADMIN", "network": "10.10.10.0", "subnet_mask": "255.255.255.0", "gateway": "10.10.10.1"}],
                        "svis": [{"vlan_id": 10, "ip_address": "10.10.10.1", "subnet_mask": "255.255.255.0"}],
                    },
                },
                {
                    "area_key": "edge",
                    "names": ["R1"],
                    "model": "2911",
                    "role_template": "router",
                    "config": {
                        "interfaces": [{"interface_name": "GigabitEthernet0/0", "ip_address": "10.20.0.1", "subnet_mask": "255.255.255.252"}],
                        "static_routes": [{"network": "0.0.0.0", "subnet_mask": "0.0.0.0", "next_hop": "10.20.0.2"}],
                    },
                },
            ],
        }
        package = build_topology_package_from_spec(spec, self.validator)
        cli_ops = [step for step in package["runtime_operations"] if step["kind"] == "send_cli_commands"]
        core_cmds = next(step["arguments"]["commands"] for step in cli_ops if step["arguments"]["device"] == "CORE1")
        router_cmds = next(step["arguments"]["commands"] for step in cli_ops if step["arguments"]["device"] == "R1")
        self.assertIn("ip routing", core_cmds)
        self.assertIn("interface vlan 10", core_cmds)
        self.assertIn("interface GigabitEthernet0/0", router_cmds)
        self.assertIn("ip route 0.0.0.0 0.0.0.0 10.20.0.2", router_cmds)

    def test_extracts_wireless_and_iot_profile_sections(self) -> None:
        spec = {
            "name": "smart_lab",
            "servers": {"iot": {"device_name": "IOT-SRV", "registration_ip": "10.0.0.10", "registration_server": "iot.local", "account": {"username": "iot", "password": "pw"}}},
            "devices": [
                {"area_key": "wireless", "names": ["AP1"], "role_template": "access_point", "candidate_models": ["AccessPoint-PT"], "candidate_type_codes": [7], "switch_name": "SW1", "switch_port": "FastEthernet0/10", "ssid": "SSID1", "password": "pw"},
                {"area_key": "wireless", "names": ["PHONE1"], "role_template": "wireless_client", "candidate_models": ["Smartphone"], "candidate_type_codes": [20], "preferred_ssid": "SSID1", "password": "pw"},
                {"area_key": "iot", "names": ["DOOR1"], "role_template": "iot_endpoint", "candidate_models": ["Smart Door"], "candidate_type_codes": [28], "kind": "Smart Door", "config": {"ip_mode": "static", "ip_address": "10.0.0.50", "subnet_mask": "255.255.255.0", "default_gateway": "10.0.0.1", "dns_server": "10.0.0.10", "preferred_ssid": "IOT", "password": "iotpw", "registration_mode": "remote_server", "registration_server": "iot.local", "registration_ip": "10.0.0.10", "registration_username": "iot", "registration_password": "pw"}},
            ],
        }
        package = build_topology_package_from_spec(spec, self.validator)
        self.assertEqual(package["runtime_profile"]["wireless"]["access_points"][0]["name"], "AP1")
        self.assertEqual(package["runtime_profile"]["wireless"]["clients"][0]["name"], "PHONE1")
        self.assertEqual(package["runtime_profile"]["iot_devices"][0]["name"], "DOOR1")
        self.assertEqual(package["runtime_profile"]["iot_devices"][0]["registration_server"], "iot.local")
        self.assertEqual(package["runtime_profile"]["iot_devices"][0]["ip_mode"], "static")
        candidate_ops = [step for step in package["runtime_operations"] if step["kind"] == "add_candidate_device"]
        self.assertEqual(len(candidate_ops), 3)

    def test_selects_wireless_module_for_validated_pc_wireless_client(self) -> None:
        spec = {
            "name": "wifi_pc_lab",
            "devices": [
                {
                    "area_key": "wireless",
                    "names": ["PC-WIFI-1"],
                    "model": "PC-PT",
                    "role_template": "wireless_client",
                    "wireless_standard": "802.11ac",
                    "preferred_ssid": "STAFF",
                    "password": "pw",
                    "config": {"ip_mode": "dhcp"},
                }
            ],
        }
        package = build_topology_package_from_spec(spec, self.validator)
        add_op = next(step for step in package["runtime_operations"] if step["kind"] == "add_device")
        host_op = next(step for step in package["runtime_operations"] if step["kind"] == "configure_pc_ip")
        self.assertEqual(add_op["arguments"]["physical_modules"][0]["module_id"], "PT-HOST-NM-1W-AC")
        self.assertEqual(host_op["arguments"]["port"], "Wireless0")

    def test_selects_gigabit_module_from_link_preference(self) -> None:
        spec = {
            "name": "gig_pc_lab",
            "devices": [
                {"area_key": "core", "names": ["SW1"], "model": "2960-24TT", "role_template": "switch"},
                {"area_key": "users", "names": ["PC01"], "model": "PC-PT", "role_template": "host", "config": {"ip_mode": "dhcp"}},
            ],
            "links": [
                {
                    "topology": "direct",
                    "left_device": "SW1",
                    "right_device": "PC01",
                    "left_port_preference": "gigabit",
                    "right_port_preference": "gigabit",
                    "link_type": "copper_straight_through",
                }
            ],
        }
        package = build_topology_package_from_spec(spec, self.validator)
        add_op = next(step for step in package["runtime_operations"] if step["kind"] == "add_device" and step["arguments"]["device_name"] == "PC01")
        connect_op = next(step for step in package["runtime_operations"] if step["kind"] == "connect_devices")
        self.assertEqual(add_op["arguments"]["physical_modules"][0]["module_id"], "PT-HOST-NM-1CGE")
        self.assertEqual(connect_op["arguments"]["right_port"], "GigabitEthernet0")

    def test_honors_explicit_audio_module_requirements(self) -> None:
        spec = {
            "name": "audio_pc_lab",
            "devices": [
                {
                    "area_key": "media",
                    "names": ["PC-AUDIO-1"],
                    "model": "PC-PT",
                    "module_requirements": [
                        {"required_tags": ["audio", "input"], "slot_index": 0, "adopt_ports": False},
                        {"required_tags": ["audio", "output"], "slot_index": 1, "adopt_ports": False},
                    ],
                }
            ],
        }
        package = build_topology_package_from_spec(spec, self.validator)
        add_op = next(step for step in package["runtime_operations"] if step["kind"] == "add_device")
        module_ids = [item["module_id"] for item in add_op["arguments"]["physical_modules"]]
        self.assertEqual(module_ids, ["PT-MICROPHONE", "PT-HEADPHONE"])


if __name__ == "__main__":
    unittest.main()
