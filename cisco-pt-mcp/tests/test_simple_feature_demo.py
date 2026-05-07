from __future__ import annotations

import unittest

from server.simple_feature_demo import (
    _build_simple_demo_device_positions,
    build_simple_feature_demo_profile,
)


class SimpleFeatureDemoCanvasTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = build_simple_feature_demo_profile()
        self.positions = _build_simple_demo_device_positions()
        self.areas = {area["name"]: area for area in self.profile["canvas"]["areas"]}

    def test_canvas_areas_wrap_their_devices(self) -> None:
        for area in self.profile["canvas"]["areas"]:
            for device_name in area["device_names"]:
                x, y = self.positions[device_name]
                self.assertLess(area["start_x"], x, area["name"])
                self.assertGreater(area["end_x"], x, area["name"])
                self.assertLess(area["start_y"], y, area["name"])
                self.assertGreater(area["end_y"], y, area["name"])

    def test_notes_stay_above_the_devices(self) -> None:
        for area in self.profile["canvas"]["areas"]:
            min_device_y = min(self.positions[name][1] for name in area["device_names"])
            self.assertLess(area["note_y"], min_device_y, area["name"])
            self.assertGreater(area["note_layer"], area["layer"], area["name"])

    def test_wireless_and_iot_areas_keep_expected_room(self) -> None:
        wireless = self.areas["Wireless Demo"]
        iot = self.areas["IoT Demo"]
        self.assertGreaterEqual(wireless["end_x"] - wireless["start_x"], 500)
        self.assertGreaterEqual(wireless["end_y"] - wireless["start_y"], 310)
        self.assertGreaterEqual(iot["end_y"] - iot["start_y"], 290)


if __name__ == "__main__":
    unittest.main()
