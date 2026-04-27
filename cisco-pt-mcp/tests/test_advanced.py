from __future__ import annotations

import unittest
from pathlib import Path

from server.advanced import (
    ACLApplicationSpec,
    ACLRuleSpec,
    ACLSpec,
    AccessPortSpec,
    DHCPPoolSpec,
    RouterSubinterfaceSpec,
    TrunkPortSpec,
    VLANSpec,
    build_acl_config,
    build_campus_vlan_dhcp_acl_iot_template,
    build_dhcp_pool_config,
    build_router_on_a_stick_config,
    build_validation_command_plan,
    build_vlan_switch_config,
    wildcard_from_subnet_mask,
)
from server.catalog import load_catalogs


BASE_DIR = Path(__file__).resolve().parents[1]


class AdvancedGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalogs = load_catalogs(BASE_DIR)

    def test_wildcard_conversion(self) -> None:
        self.assertEqual(wildcard_from_subnet_mask("255.255.255.0"), "0.0.0.255")
        self.assertEqual(wildcard_from_subnet_mask("255.255.255.128"), "0.0.0.127")
        self.assertEqual(wildcard_from_subnet_mask("255.255.255.192"), "0.0.0.63")
        self.assertEqual(wildcard_from_subnet_mask("255.255.255.248"), "0.0.0.7")
        self.assertEqual(wildcard_from_subnet_mask("255.255.255.252"), "0.0.0.3")

    def test_vlan_and_trunk_generation(self) -> None:
        commands = build_vlan_switch_config(
            hostname="S1",
            vlans=[VLANSpec(10, "ADMIN", "10.10.10.0", "255.255.255.0", "10.10.10.1")],
            access_ports=[AccessPortSpec("FastEthernet0/1", 10, "Admin PC")],
            trunk_ports=[TrunkPortSpec("GigabitEthernet0/1", [10, 20, 99], native_vlan=99, description="Trunk uplink")],
            management_ip="10.10.99.2",
            management_mask="255.255.255.0",
            management_gateway="10.10.99.1",
            management_vlan_id=99,
        )
        self.assertIn("vlan 10", commands)
        self.assertIn("name ADMIN", commands)
        self.assertIn("switchport access vlan 10", commands)
        self.assertIn("switchport mode trunk", commands)
        self.assertIn("switchport trunk allowed vlan 10,20,99", commands)
        self.assertIn("switchport trunk native vlan 99", commands)

    def test_router_subinterfaces_generation(self) -> None:
        commands = build_router_on_a_stick_config(
            "R1",
            [
                RouterSubinterfaceSpec("GigabitEthernet0/0", 10, "10.10.10.1", "255.255.255.0"),
                RouterSubinterfaceSpec("GigabitEthernet0/0", 99, "10.10.99.1", "255.255.255.0", native_vlan=True),
            ],
        )
        self.assertIn("interface GigabitEthernet0/0", commands)
        self.assertIn("no shutdown", commands)
        self.assertIn("interface GigabitEthernet0/0.10", commands)
        self.assertIn("encapsulation dot1Q 10", commands)
        self.assertIn("interface GigabitEthernet0/0.99", commands)
        self.assertIn("encapsulation dot1Q 99 native", commands)

    def test_dhcp_pool_generation(self) -> None:
        commands = build_dhcp_pool_config(
            [
                DHCPPoolSpec(
                    name="VLAN10_ADMIN_POOL",
                    network="10.10.10.0",
                    subnet_mask="255.255.255.0",
                    default_router="10.10.10.1",
                    dns_server="8.8.8.8",
                    excluded_ranges=[("10.10.10.1", "10.10.10.20")],
                )
            ]
        )
        self.assertIn("ip dhcp excluded-address 10.10.10.1 10.10.10.20", commands)
        self.assertIn("ip dhcp pool VLAN10_ADMIN_POOL", commands)
        self.assertIn("network 10.10.10.0 255.255.255.0", commands)
        self.assertIn("default-router 10.10.10.1", commands)

    def test_acl_generation(self) -> None:
        commands = build_acl_config(
            [
                ACLSpec(
                    name="STUDENTS_RESTRICTIONS",
                    acl_type="extended",
                    rules=[
                        ACLRuleSpec(
                            action="deny",
                            protocol="ip",
                            source="10.10.20.0",
                            source_wildcard="0.0.0.255",
                            destination="10.10.30.0",
                            destination_wildcard="0.0.0.255",
                        ),
                        ACLRuleSpec(
                            action="permit",
                            protocol="ip",
                            source="10.10.20.0",
                            source_wildcard="0.0.0.255",
                            destination="any",
                        ),
                    ],
                    applications=[ACLApplicationSpec("GigabitEthernet0/0.20", "in")],
                )
            ]
        )
        self.assertIn("ip access-list extended STUDENTS_RESTRICTIONS", commands)
        self.assertIn("deny ip 10.10.20.0 0.0.0.255 10.10.30.0 0.0.0.255", commands)
        self.assertIn("permit ip 10.10.20.0 0.0.0.255 any", commands)
        self.assertIn("ip access-group STUDENTS_RESTRICTIONS in", commands)

    def test_advanced_template_generation(self) -> None:
        template = build_campus_vlan_dhcp_acl_iot_template(self.catalogs)
        self.assertEqual(template.name, "campus_vlan_dhcp_acl_iot")
        self.assertEqual(len(template.vlans), 5)
        self.assertTrue(any(vlan.vlan_id == 99 and vlan.name == "MANAGEMENT" for vlan in template.vlans))
        self.assertTrue(any(pool.name == "VLAN10_ADMIN_POOL" for pool in template.dhcp_pools))
        self.assertTrue(any(acl.name == "STUDENTS_RESTRICTIONS" for acl in template.acls))
        self.assertGreaterEqual(len(template.devices), 8)
        self.assertGreaterEqual(len(template.links), 6)
        self.assertFalse(template.execution_supported)

    def test_validation_command_plan(self) -> None:
        commands = build_validation_command_plan()
        self.assertIn("show vlan brief", commands["switch"])
        self.assertIn("show interfaces trunk", commands["switch"])
        self.assertIn("show ip dhcp pool", commands["router"])
        self.assertIn("show access-lists", commands["router"])


if __name__ == "__main__":
    unittest.main()
