from __future__ import annotations

import unittest

from server.neocampus import build_neocampus_university_package


class NeoCampusGenerationTests(unittest.TestCase):
    def test_package_contains_expected_structure(self) -> None:
        package = build_neocampus_university_package()
        self.assertEqual(package["name"], "neocampus_university_infrastructure")
        self.assertTrue(package["execution_supported"])
        self.assertEqual(len(package["vlans"]), 10)
        self.assertGreaterEqual(len(package["devices"]), 30)
        self.assertGreaterEqual(len(package["links"]), 20)
        self.assertIn("CORE-SW1", package["configs"])
        self.assertIn("EDGE-R", package["configs"])
        self.assertIn("server_plan", package)
        self.assertIn("wireless_plan", package)
        self.assertIn("iot_plan", package)
        self.assertIn("runtime_profile", package)
        self.assertIn("canvas_plan", package)

    def test_runtime_operations_cover_core_actions(self) -> None:
        package = build_neocampus_university_package()
        runtime_operations = package["runtime_operations"]
        kinds = {item["kind"] for item in runtime_operations}
        self.assertIn("add_device", kinds)
        self.assertIn("connect_devices", kinds)
        self.assertIn("send_cli_commands", kinds)
        self.assertIn("configure_pc_ip", kinds)
        self.assertTrue(any(item["kind"] == "send_cli_commands" and item["arguments"]["device"] == "CORE-SW1" for item in runtime_operations))
        self.assertTrue(any(item["kind"] == "configure_pc_ip" and item["arguments"]["device_name"] == "DNS-SRV" for item in runtime_operations))

    def test_runtime_profile_matches_required_services(self) -> None:
        package = build_neocampus_university_package()
        profile = package["runtime_profile"]
        self.assertEqual(profile["servers"]["dhcp"]["device_name"], "DHCP-SRV")
        self.assertEqual(len(profile["servers"]["dhcp"]["pools"]), 7)
        self.assertEqual(profile["servers"]["dns"]["records"][0], ["neocampus.edu", "10.10.50.13"])
        self.assertEqual(profile["servers"]["mail"]["sample_client"]["device_name"], "ADMIN-PC1")
        self.assertEqual(len(profile["wireless"]["access_points"]), 2)
        self.assertEqual({item["name"] for item in profile["wireless"]["clients"]}, {"STUD-PHONE1", "GUEST-PHONE1", "IOT-TABLET1", "IOT-TABLET2"})
        self.assertEqual(len(profile["iot_devices"]), 8)
        self.assertEqual(len(profile["canvas"]["areas"]), 12)


if __name__ == "__main__":
    unittest.main()
