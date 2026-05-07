from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def artifact_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "neocampus_reports"


def write_status_artifacts(state: dict[str, Any]) -> dict[str, str]:
    target_dir = artifact_dir()
    target_dir.mkdir(parents=True, exist_ok=True)

    enriched = dict(state)
    enriched.setdefault("generated_at_utc", datetime.now(timezone.utc).isoformat())

    state_path = target_dir / "service_config_state.json"
    manual_path = target_dir / "manual_remaining_steps.md"
    limitations_path = target_dir / "automation_limitations.md"

    state_path.write_text(json.dumps(enriched, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    manual_path.write_text(build_manual_steps_markdown(enriched), encoding="utf-8")
    limitations_path.write_text(build_limitations_markdown(enriched), encoding="utf-8")

    return {
        "service_config_state": str(state_path),
        "manual_remaining_steps": str(manual_path),
        "automation_limitations": str(limitations_path),
    }


def build_manual_steps_markdown(state: dict[str, Any]) -> str:
    manual_steps = _dedupe_strings(state.get("manual_steps", []))
    attempted = state.get("attempted_operations", [])
    automated = state.get("automated_operations", [])

    lines = [
        "# Manual Remaining Steps",
        "",
        "## Automated",
        "",
    ]
    if automated:
        lines.extend(f"- {item}" for item in automated)
    else:
        lines.append("- No automated operations were recorded.")

    lines.extend([
        "",
        "## Attempted",
        "",
    ])
    if attempted:
        lines.extend(f"- {item}" for item in attempted)
    else:
        lines.append("- No attempted operations were recorded.")

    lines.extend([
        "",
        "## Remaining Manual GUI Steps",
        "",
    ])
    if manual_steps:
        lines.extend(f"- {item}" for item in manual_steps)
    else:
        lines.append("- No remaining manual steps were recorded.")
    lines.append("")
    return "\n".join(lines)


def build_limitations_markdown(state: dict[str, Any]) -> str:
    limitations = _dedupe_strings(state.get("limitations", []))
    validation = state.get("validation", {})
    findings = validation.get("findings", [])

    lines = [
        "# Automation Limitations",
        "",
        "## Summary",
        "",
        f"- Complete: {bool(validation.get('complete', False))}",
        f"- Generated At (UTC): {state.get('generated_at_utc', 'unknown')}",
        "",
        "## Limitations",
        "",
    ]
    if limitations:
        lines.extend(f"- {item}" for item in limitations)
    else:
        lines.append("- No explicit limitations were recorded.")

    lines.extend([
        "",
        "## Validation Findings",
        "",
    ])
    if findings:
        for finding in findings:
            subject = f" [{finding.get('subject')}]" if finding.get("subject") else ""
            lines.append(f"- {finding.get('check', 'check')}{subject}: {finding.get('status', 'unknown')} - {finding.get('message', '')}")
    else:
        lines.append("- No validation findings were recorded.")
    lines.append("")
    return "\n".join(lines)


def _dedupe_strings(items: list[Any]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        text = str(item)
        if text not in seen:
            seen.add(text)
            result.append(text)
    return result
