from __future__ import annotations

import unittest
from pathlib import Path

from server.bridge_state import BridgeState
from server.catalog import load_catalogs
from server.toolkit import PacketTracerTools


BASE_DIR = Path(__file__).resolve().parents[1]


class ToolkitIoTTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalogs = load_catalogs(BASE_DIR)

    def setUp(self) -> None:
        self.tools = PacketTracerTools(BridgeState("http://127.0.0.1:37000"), self.catalogs)

    def test_iot_and_candidate_tools_are_exposed(self) -> None:
        definitions = {tool.name for tool in self.tools.list_tools()}
        self.assertIn("pt_add_candidate_device", definitions)
        self.assertIn("pt_connect_candidate_devices", definitions)
        self.assertIn("pt_configure_iot_server", definitions)
        self.assertIn("pt_configure_iot_device", definitions)

    def test_endpoint_ip_payload_supports_static_and_dhcp(self) -> None:
        static_payload = self.tools._build_endpoint_ip_payload(
            {
                "device_name": "IOT-1",
                "interface_name": "Wireless0",
                "ip_address": "10.20.30.40",
                "subnet_mask": "255.255.255.0",
                "default_gateway": "10.20.30.1",
                "dns_server": "10.20.30.10",
            },
            default_port="Wireless0",
        )
        dhcp_payload = self.tools._build_endpoint_ip_payload(
            {
                "device_name": "IOT-2",
                "interface_name": "Wireless0",
                "dhcp": True,
            },
            default_port="Wireless0",
        )
        self.assertEqual(static_payload["port"], "Wireless0")
        self.assertEqual(static_payload["ip_address"], "10.20.30.40")
        self.assertEqual(dhcp_payload["dhcp"], True)


if __name__ == "__main__":
    unittest.main()
