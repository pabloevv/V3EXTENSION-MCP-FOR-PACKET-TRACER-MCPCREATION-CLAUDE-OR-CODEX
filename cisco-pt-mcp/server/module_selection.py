from __future__ import annotations

from collections import Counter
from typing import Any

from .validation import CatalogValidator, ValidationError


def plan_device_modules(
    *,
    device: dict[str, Any],
    resolved_model: str | None,
    incident_links: list[dict[str, Any]],
    validator: CatalogValidator,
) -> dict[str, Any]:
    existing_port_names = [str(item).strip() for item in device.get("port_names", []) if str(item).strip()]
    primary_port = str(device.get("primary_port") or "").strip() or None
    if not resolved_model:
        return {
            "physical_modules": [],
            "selected_module_ids": [],
            "port_names": existing_port_names,
            "primary_port": primary_port,
            "selection_mode": "skipped",
        }

    explicit_plan = validator.validate_module_plan(resolved_model, device.get("physical_modules"))
    if explicit_plan:
        selected_modules = [item["module_id"] for item in explicit_plan]
        generated_ports, generated_primary = _extract_ports_from_modules(selected_modules, validator)
        return {
            "physical_modules": explicit_plan,
            "selected_module_ids": selected_modules,
            "port_names": _merge_port_names(generated_ports, existing_port_names, _get_base_ports(resolved_model, validator)),
            "primary_port": primary_port or generated_primary,
            "selection_mode": "explicit",
        }

    requirements = _normalize_module_requirements(device.get("module_requirements"))
    requirements.extend(_infer_module_requirements(device, resolved_model, incident_links, validator))
    if not requirements:
        return {
            "physical_modules": [],
            "selected_module_ids": [],
            "port_names": existing_port_names,
            "primary_port": primary_port,
            "selection_mode": "none",
        }

    available_module_ids = _get_available_module_ids(device, resolved_model, validator)
    if not available_module_ids:
        raise ValidationError(
            "module_selection_unavailable",
            f"Model {resolved_model} has no module catalog pool for automatic selection",
            {"model": resolved_model},
        )

    used_slots: set[int] = set()
    selected_plan: list[dict[str, Any]] = []
    selected_modules: list[str] = []
    selected_ports: list[str] = []
    selected_primary = primary_port

    for index, requirement in enumerate(requirements):
        slot_index = _resolve_slot_index(requirement, index, used_slots)
        module_id = str(requirement.get("module_id") or "").strip()
        is_remove_only = module_id in {"remove_only", "none"}
        if not module_id and not is_remove_only:
            module_id = _select_best_module(
                requirement=requirement,
                available_module_ids=available_module_ids,
                validator=validator,
            )
        used_slots.add(slot_index)
        selected_modules.append(module_id)
        selected_plan.append(
            {
                "module_id": module_id,
                "slot_index": slot_index,
                "remove_existing": bool(requirement.get("remove_existing", True)),
            }
        )
        if is_remove_only:
            continue
        module_meta = validator.get_module_meta(module_id)
        if not module_meta:
            continue
        if requirement.get("adopt_ports", True):
            selected_ports.extend([str(item).strip() for item in module_meta.get("port_names", []) if str(item).strip()])
        if not selected_primary and requirement.get("make_primary_port", True):
            module_primary = str(module_meta.get("primary_port") or "").strip()
            if module_primary:
                selected_primary = module_primary

    validated_plan = validator.validate_module_plan(resolved_model, selected_plan)
    return {
        "physical_modules": validated_plan,
        "selected_module_ids": selected_modules,
        "port_names": _merge_port_names(selected_ports, existing_port_names, _get_base_ports(resolved_model, validator)),
        "primary_port": selected_primary,
        "selection_mode": "requirements",
    }


def _normalize_module_requirements(value: Any) -> list[dict[str, Any]]:
    if value is None or value == "":
        return []
    if isinstance(value, dict):
        return [dict(value)]
    if not isinstance(value, list):
        raise ValidationError("invalid_module_requirements", "module_requirements must be an object or array")
    normalized: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            raise ValidationError("invalid_module_requirements", "Each module requirement must be an object")
        normalized.append(dict(item))
    return normalized


def _infer_module_requirements(
    device: dict[str, Any],
    resolved_model: str,
    incident_links: list[dict[str, Any]],
    validator: CatalogValidator,
) -> list[dict[str, Any]]:
    base_ports = set(_get_base_ports(resolved_model, validator))
    inferred: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, ...]] = set()

    role_template = str(device.get("role_template") or "").strip().lower()
    has_wireless_role = role_template == "wireless_client"

    if has_wireless_role and "Wireless0" not in base_ports:
        wireless_standard = _normalize_wireless_standard(device)
        tags = ["wireless"]
        preferred = ["802.11ac", "5ghz"]
        if wireless_standard:
            tags.append(wireless_standard)
            preferred = []
        _append_requirement(inferred, seen_keys, {"required_tags": tags, "preferred_tags": preferred, "slot_index": 0})

    pc_categories = {"pc", "laptop"}
    device_category = str(device.get("category") or "").strip().lower()
    is_pc_class = device_category in pc_categories or str(resolved_model or "").startswith("PC-PT") or str(resolved_model or "").startswith("Laptop-PT")
    has_explicit_module_requirements = bool(device.get("module_requirements"))
    if is_pc_class and not has_wireless_role and not has_explicit_module_requirements and "Wireless0" not in base_ports:
        needs_wireless_link = any(
            str(link.get("port_preference") or "").strip().lower() in {"wireless", "wifi"}
            or str(link.get("explicit_port") or "").strip().lower().startswith("wireless")
            for link in incident_links
        )
        if not needs_wireless_link:
            needs_gigabit = any(
                str(link.get("port_preference") or "").strip().lower() in {"gigabit", "gig", "uplink"}
                or str(link.get("explicit_port") or "").strip().lower().startswith("gigabitethernet")
                for link in incident_links
            )
            if needs_gigabit and not any(p.lower().startswith("gigabitethernet") for p in base_ports):
                _append_requirement(inferred, seen_keys, {
                    "required_tags": ["wired", "copper", "gigabit"],
                    "slot_index": 0,
                    "remove_existing": True,
                })

    wan_access = _normalize_wan_access(device)
    if wan_access and "Cellular0" not in base_ports:
        tags = ["cellular", wan_access] if wan_access != "cellular" else ["cellular"]
        _append_requirement(inferred, seen_keys, {"required_tags": tags, "slot_index": 0})

    for link in incident_links:
        explicit_port = str(link.get("explicit_port") or "").strip()
        if explicit_port and explicit_port not in base_ports:
            requirement = _build_requirement_from_port(explicit_port, link.get("link_type"))
            if requirement:
                _append_requirement(inferred, seen_keys, requirement)
            continue
        preference = str(link.get("port_preference") or "").strip().lower()
        if not preference:
            continue
        requirement = _build_requirement_from_preference(preference, link.get("link_type"))
        if requirement and not _base_ports_satisfy_requirement(base_ports, requirement):
            _append_requirement(inferred, seen_keys, requirement)
    return inferred


def _append_requirement(target: list[dict[str, Any]], seen_keys: set[tuple[str, ...]], requirement: dict[str, Any]) -> None:
    key = tuple(sorted(str(item).strip().lower() for item in requirement.get("required_tags", [])))
    if key and key in seen_keys:
        return
    if key:
        seen_keys.add(key)
    target.append(requirement)


def _build_requirement_from_port(port_name: str, link_type: Any) -> dict[str, Any] | None:
    normalized = str(port_name).strip().lower()
    if normalized.startswith("wireless"):
        return {"required_tags": ["wireless"], "slot_index": 0}
    if normalized.startswith("cellular"):
        return {"required_tags": ["cellular"], "slot_index": 0}
    if normalized.startswith("modem"):
        return {"required_tags": ["modem"], "slot_index": 0}
    if normalized.startswith("gigabitethernet"):
        medium = "fiber" if str(link_type or "").strip().lower() == "fiber" else "copper"
        return {"required_tags": ["wired", medium, "gigabit"], "slot_index": 0}
    if normalized.startswith("fastethernet"):
        medium = "fiber" if str(link_type or "").strip().lower() == "fiber" else "copper"
        return {"required_tags": ["wired", medium, "fast"], "slot_index": 0}
    return None


def _build_requirement_from_preference(preference: str, link_type: Any) -> dict[str, Any] | None:
    medium = "fiber" if str(link_type or "").strip().lower() == "fiber" else "copper"
    if preference in {"gigabit", "gig", "uplink"}:
        return {"required_tags": ["wired", medium, "gigabit"], "slot_index": 0}
    if preference in {"fastethernet", "fast", "access"}:
        return {"required_tags": ["wired", medium, "fast"], "slot_index": 0}
    if preference in {"wireless", "wifi"}:
        return {"required_tags": ["wireless"], "slot_index": 0}
    if preference in {"cellular", "4g", "5g"}:
        tags = ["cellular", preference] if preference != "cellular" else ["cellular"]
        return {"required_tags": tags, "slot_index": 0}
    return None


def _base_ports_satisfy_requirement(base_ports: set[str], requirement: dict[str, Any]) -> bool:
    tags = {str(item).strip().lower() for item in requirement.get("required_tags", [])}
    lowered_ports = {str(item).strip().lower() for item in base_ports}
    if "wireless" in tags:
        return any(port.startswith("wireless") for port in lowered_ports)
    if "cellular" in tags:
        return any(port.startswith("cellular") for port in lowered_ports)
    if "modem" in tags:
        return any(port.startswith("modem") for port in lowered_ports)
    if "gigabit" in tags:
        return any(port.startswith("gigabitethernet") for port in lowered_ports)
    if "fast" in tags or "fastethernet" in tags:
        return any(port.startswith("fastethernet") for port in lowered_ports)
    return False


def _normalize_wireless_standard(device: dict[str, Any]) -> str | None:
    for value in [
        device.get("wireless_standard"),
        (device.get("config") or {}).get("wireless_standard"),
    ]:
        if not value:
            continue
        text = str(value).strip().lower()
        if text in {"n", "802.11n"}:
            return "802.11n"
        if text in {"ac", "802.11ac", "wifi6", "wi-fi6"}:
            return "802.11ac"
        if text in {"a", "802.11a"}:
            return "802.11a"
    return None


def _normalize_wan_access(device: dict[str, Any]) -> str | None:
    for value in [
        device.get("wan_access"),
        (device.get("config") or {}).get("wan_access"),
    ]:
        if not value:
            continue
        text = str(value).strip().lower()
        if text in {"5g"}:
            return "5g"
        if text in {"4g", "3g", "3g/4g", "lte"}:
            return "4g"
        if text in {"cellular"}:
            return "cellular"
    return None


def _get_available_module_ids(device: dict[str, Any], resolved_model: str, validator: CatalogValidator) -> list[str]:
    requested = [str(item).strip() for item in device.get("available_module_ids", []) if str(item).strip()]
    if requested:
        return requested
    meta = validator.get_device_meta(resolved_model)
    return [str(item).strip() for item in meta.get("supported_modules", []) if str(item).strip()]


def _select_best_module(
    *,
    requirement: dict[str, Any],
    available_module_ids: list[str],
    validator: CatalogValidator,
) -> str:
    preferred_module_ids = [str(item).strip() for item in requirement.get("preferred_module_ids", []) if str(item).strip()]
    required_tags = {str(item).strip().lower() for item in requirement.get("required_tags", []) if str(item).strip()}
    preferred_tags = {str(item).strip().lower() for item in requirement.get("preferred_tags", []) if str(item).strip()}
    excluded_tags = {str(item).strip().lower() for item in requirement.get("excluded_tags", []) if str(item).strip()}

    candidates: list[tuple[int, int, str]] = []
    for module_id in available_module_ids:
        module_meta = validator.get_module_meta(module_id)
        if not module_meta:
            continue
        module_tags = {str(item).strip().lower() for item in module_meta.get("tags", []) if str(item).strip()}
        if required_tags and not required_tags.issubset(module_tags):
            continue
        if excluded_tags.intersection(module_tags):
            continue
        preferred_boost = 100 if module_id in preferred_module_ids else 0
        tag_score = len(module_tags.intersection(preferred_tags))
        tie_break = -len(module_meta.get("port_names", []))
        candidates.append((preferred_boost + tag_score, tie_break, module_id))

    if not candidates:
        raise ValidationError(
            "module_selection_failed",
            "No compatible module found for requirement",
            {"requirement": requirement, "available_module_ids": available_module_ids},
        )

    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    return candidates[0][2]


def _resolve_slot_index(requirement: dict[str, Any], index: int, used_slots: set[int]) -> int:
    if requirement.get("slot_index") is not None:
        slot_index = int(requirement["slot_index"])
        if slot_index in used_slots:
            raise ValidationError("duplicate_module_slot", f"Duplicate module slot index: {slot_index}", {"slot_index": slot_index})
        return slot_index
    slot_index = index
    while slot_index in used_slots:
        slot_index += 1
    return slot_index


def _extract_ports_from_modules(module_ids: list[str], validator: CatalogValidator) -> tuple[list[str], str | None]:
    port_names: list[str] = []
    primary_port = None
    for module_id in module_ids:
        module_meta = validator.get_module_meta(module_id)
        if not module_meta:
            continue
        port_names.extend([str(item).strip() for item in module_meta.get("port_names", []) if str(item).strip()])
        if not primary_port:
            candidate_primary = str(module_meta.get("primary_port") or "").strip()
            if candidate_primary:
                primary_port = candidate_primary
    return port_names, primary_port


def _merge_port_names(selected_ports: list[str], explicit_ports: list[str], base_ports: list[str]) -> list[str]:
    merged: list[str] = []
    counts = Counter(selected_ports + explicit_ports + base_ports)
    for source in [selected_ports, explicit_ports, base_ports]:
        for port_name in source:
            if port_name and counts[port_name] and port_name not in merged:
                merged.append(port_name)
    return merged


def _get_base_ports(model: str, validator: CatalogValidator) -> list[str]:
    device_meta = validator.get_device_meta(model)
    base_ports = [str(item).strip() for item in device_meta.get("base_ports", []) if str(item).strip()]
    if base_ports:
        return base_ports
    return validator.get_ports_for_model(model)
