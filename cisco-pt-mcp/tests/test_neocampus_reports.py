from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from server.neocampus_reports import build_limitations_markdown, build_manual_steps_markdown, write_status_artifacts


class NeoCampusReportTests(unittest.TestCase):
    def test_markdown_builders_include_manual_and_limitations(self) -> None:
        state = {
            "generated_at_utc": "2026-05-06T00:00:00+00:00",
            "automated_operations": ["server_services", "canvas_notes"],
            "attempted_operations": ["server_services", "canvas_notes", "wireless"],
            "manual_steps": ["Open WEB-SRV > Services > HTTP."],
            "limitations": ["HttpsServer process is unavailable on WEB-SRV."],
            "validation": {
                "complete": False,
                "findings": [
                    {"check": "web_test_passed", "status": "warning", "message": "Web content did not match expected portal page"},
                ],
            },
        }
        self.assertIn("Open WEB-SRV > Services > HTTP.", build_manual_steps_markdown(state))
        self.assertIn("HttpsServer process is unavailable on WEB-SRV.", build_limitations_markdown(state))

    def test_write_status_artifacts_creates_expected_files(self) -> None:
        state = {
            "automated_operations": ["server_services"],
            "attempted_operations": ["server_services", "validation"],
            "manual_steps": ["Open IOT-SRV > Services > IoT."],
            "limitations": ["IoT account creation could not be verified."],
            "validation": {"complete": False, "findings": []},
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir)
            with patch("server.neocampus_reports.artifact_dir", return_value=target):
                paths = write_status_artifacts(state)
            self.assertTrue((target / "service_config_state.json").exists())
            self.assertTrue((target / "manual_remaining_steps.md").exists())
            self.assertTrue((target / "automation_limitations.md").exists())
            self.assertEqual(paths["service_config_state"], str(target / "service_config_state.json"))


if __name__ == "__main__":
    unittest.main()
