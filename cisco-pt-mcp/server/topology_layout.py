from __future__ import annotations

import math
from collections import defaultdict
from typing import Any


def _titleize_area_key(area_key: str) -> str:
    words = str(area_key).replace("-", " ").replace("_", " ").split()
    return " ".join(word.capitalize() for word in words) or "Unnamed"


def _auto_area_name(area_key: str, area_index: int) -> str:
    return f"Area {area_index:02d} - {_titleize_area_key(area_key)}"


def _infer_name_prefix(spec: dict[str, Any]) -> str:
    if spec.get("name_prefix"):
        return str(spec["name_prefix"])
    model = str(spec.get("model", "DEV"))
    cleaned = "".join(ch for ch in model.upper() if ch.isalpha())
    return (cleaned[:4] or "DEV") + "-"


def _resolve_device_names(spec: dict[str, Any]) -> list[str]:
    explicit_names = spec.get("names")
    if explicit_names:
        return [str(name) for name in explicit_names]
    count = int(spec.get("count", 1))
    start_index = int(spec.get("start_index", 1))
    name_prefix = _infer_name_prefix(spec)
    width = max(2, len(str(start_index + count - 1)))
    return [f"{name_prefix}{index:0{width}d}" for index in range(start_index, start_index + count)]


def _clone_area_spec(area_spec: dict[str, Any], area_key: str) -> dict[str, Any]:
    normalized = dict(area_spec)
    normalized["key"] = area_key
    normalized["band"] = int(normalized.get("band", 0))
    normalized["order"] = int(normalized.get("order", 0))
    normalized["layer"] = int(normalized.get("layer", 1))
    normalized["color"] = list(normalized.get("color", [120, 120, 120]))
    normalized["slot_dx"] = int(normalized.get("slot_dx", 100))
    normalized["slot_dy"] = int(normalized.get("slot_dy", 120))
    normalized["columns"] = int(normalized.get("columns", 0))
    normalized["min_width"] = int(normalized.get("min_width", 220))
    normalized["min_height"] = int(normalized.get("min_height", 180))
    normalized["padding"] = {
        "left": int(normalized.get("padding", {}).get("left", 50)),
        "right": int(normalized.get("padding", {}).get("right", 50)),
        "top": int(normalized.get("padding", {}).get("top", 60)),
        "bottom": int(normalized.get("padding", {}).get("bottom", 80)),
    }
    normalized["note_offset"] = {
        "x": int(normalized.get("note_offset", {}).get("x", 15)),
        "y": int(normalized.get("note_offset", {}).get("y", 15)),
    }
    normalized["note_layer_delta"] = int(normalized.get("note_layer_delta", 100))
    normalized["device_top_offset"] = int(normalized.get("device_top_offset", 85))
    return normalized


def _build_area_catalog(area_specs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    catalog: dict[str, dict[str, Any]] = {}
    for area_spec in area_specs:
        area_key = str(area_spec["key"])
        catalog[area_key] = _clone_area_spec(area_spec, area_key)
    return catalog


def _build_device_records(device_specs: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    devices: list[dict[str, Any]] = []
    devices_by_area: dict[str, list[dict[str, Any]]] = defaultdict(list)
    creation_index = 1

    for spec in device_specs:
        area_key = str(spec["area_key"])
        names = _resolve_device_names(spec)
        base_fields = {
            key: value
            for key, value in spec.items()
            if key not in {"names", "count", "start_index", "area_key"}
        }
        for slot_index, name in enumerate(names):
            device = dict(base_fields)
            device["name"] = name
            device["area_key"] = area_key
            device["layout_device_id"] = f"DEV-{creation_index:04d}"
            device["creation_index"] = creation_index
            device["slot_index"] = slot_index
            devices.append(device)
            devices_by_area[area_key].append(device)
            creation_index += 1

    return devices, devices_by_area


def _area_sort_key(area_spec: dict[str, Any]) -> tuple[int, int, str]:
    return area_spec["band"], area_spec["order"], area_spec["key"]


def build_topology_layout(
    *,
    area_specs: list[dict[str, Any]],
    device_specs: list[dict[str, Any]],
    planner: dict[str, Any] | None = None,
) -> dict[str, Any]:
    planner = planner or {}
    margin_x = int(planner.get("margin_x", 20))
    margin_y = int(planner.get("margin_y", 20))
    band_gap = int(planner.get("band_gap", 30))
    area_gap_x = int(planner.get("area_gap_x", 30))

    area_catalog = _build_area_catalog(area_specs)
    devices, devices_by_area = _build_device_records(device_specs)

    discovered_area_keys = list(area_catalog.keys())
    for area_key in devices_by_area:
        if area_key not in area_catalog:
            area_catalog[area_key] = _clone_area_spec({}, area_key)
            area_catalog[area_key]["order"] = len(discovered_area_keys)
            discovered_area_keys.append(area_key)

    ordered_area_specs = sorted(area_catalog.values(), key=_area_sort_key)
    areas: list[dict[str, Any]] = []
    y_cursor = margin_y
    area_index = 1

    bands: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for area_spec in ordered_area_specs:
        bands[area_spec["band"]].append(area_spec)

    for band in sorted(bands):
        x_cursor = margin_x
        band_height = 0
        for area_spec in sorted(bands[band], key=_area_sort_key):
            area_devices = devices_by_area.get(area_spec["key"], [])
            device_count = max(1, len(area_devices))
            columns = area_spec["columns"] or max(1, min(4, math.ceil(math.sqrt(device_count))))
            rows = max(1, math.ceil(device_count / columns))
            padding = area_spec["padding"]
            slot_dx = area_spec["slot_dx"]
            slot_dy = area_spec["slot_dy"]
            width = max(
                area_spec["min_width"],
                padding["left"] + padding["right"] + 80 + max(0, columns - 1) * slot_dx,
            )
            height = max(
                area_spec["min_height"],
                area_spec["device_top_offset"] + padding["bottom"] + 40 + max(0, rows - 1) * slot_dy,
            )
            start_x = x_cursor
            start_y = y_cursor
            end_x = start_x + width
            end_y = start_y + height
            note_offset = area_spec["note_offset"]
            area_name = str(area_spec.get("name") or _auto_area_name(area_spec["key"], area_index))

            area = {
                "area_id": f"AREA-{area_index:03d}",
                "area_key": area_spec["key"],
                "name": area_name,
                "start_x": start_x,
                "start_y": start_y,
                "end_x": end_x,
                "end_y": end_y,
                "note_x": start_x + note_offset["x"],
                "note_y": start_y + note_offset["y"],
                "layer": area_spec["layer"],
                "note_layer": area_spec["layer"] + area_spec["note_layer_delta"],
                "color": list(area_spec["color"]),
                "device_names": [],
                "note_lines": area_spec.get("note_lines"),
                "band": band,
                "order": area_spec["order"],
                "columns": columns,
                "rows": rows,
            }

            device_origin_x = start_x + padding["left"]
            device_origin_y = start_y + area_spec["device_top_offset"]
            for device_slot, device in enumerate(area_devices):
                row = device_slot // columns
                col = device_slot % columns
                device["x"] = device_origin_x + col * slot_dx
                device["y"] = device_origin_y + row * slot_dy
                device["area_id"] = area["area_id"]
                device["area_name"] = area_name
                device["slot_row"] = row
                device["slot_col"] = col
                area["device_names"].append(device["name"])

            areas.append(area)
            x_cursor = end_x + area_gap_x
            band_height = max(band_height, height)
            area_index += 1

        y_cursor += band_height + band_gap

    return {
        "devices": devices,
        "areas": areas,
    }
