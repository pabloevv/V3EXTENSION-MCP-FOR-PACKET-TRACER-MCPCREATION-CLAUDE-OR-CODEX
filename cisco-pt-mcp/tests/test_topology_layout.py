from __future__ import annotations

import unittest

from server.topology_layout import build_topology_layout


class TopologyLayoutTests(unittest.TestCase):
    def test_auto_area_name_and_device_names(self) -> None:
        layout = build_topology_layout(
            area_specs=[],
            device_specs=[
                {
                    "area_key": "dynamic_lab",
                    "model": "PC-PT",
                    "count": 5,
                    "name_prefix": "PC",
                    "runtime_group": "base",
                }
            ],
        )
        self.assertEqual(len(layout["areas"]), 1)
        self.assertEqual(layout["areas"][0]["name"], "Area 01 - Dynamic Lab")
        self.assertEqual([device["name"] for device in layout["devices"]], ["PC01", "PC02", "PC03", "PC04", "PC05"])

    def test_devices_get_ids_slots_and_area_metadata(self) -> None:
        layout = build_topology_layout(
            area_specs=[{"key": "servers", "name": "Servers", "columns": 2}],
            device_specs=[
                {
                    "area_key": "servers",
                    "names": ["SRV-A", "SRV-B", "SRV-C"],
                    "model": "Server-PT",
                    "runtime_group": "base",
                }
            ],
        )
        area = layout["areas"][0]
        self.assertEqual(area["area_id"], "AREA-001")
        self.assertEqual(area["device_names"], ["SRV-A", "SRV-B", "SRV-C"])
        self.assertEqual(layout["devices"][0]["layout_device_id"], "DEV-0001")
        self.assertEqual(layout["devices"][2]["slot_row"], 1)
        self.assertEqual(layout["devices"][2]["slot_col"], 0)
        self.assertEqual(layout["devices"][1]["area_name"], "Servers")

    def test_area_bounds_wrap_generated_devices(self) -> None:
        layout = build_topology_layout(
            area_specs=[{"key": "wireless", "name": "Wireless", "columns": 3, "min_width": 500, "min_height": 300}],
            device_specs=[
                {
                    "area_key": "wireless",
                    "names": ["AP-1", "AP-2", "AP-3", "CLIENT-1", "CLIENT-2"],
                    "model": "Laptop-PT",
                    "runtime_group": "wireless_client",
                }
            ],
        )
        area = layout["areas"][0]
        self.assertLess(area["note_y"], min(device["y"] for device in layout["devices"]))
        self.assertGreater(area["note_layer"], area["layer"])
        for device in layout["devices"]:
            self.assertGreater(device["x"], area["start_x"])
            self.assertLess(device["x"], area["end_x"])
            self.assertGreater(device["y"], area["start_y"])
            self.assertLess(device["y"], area["end_y"])


if __name__ == "__main__":
    unittest.main()
