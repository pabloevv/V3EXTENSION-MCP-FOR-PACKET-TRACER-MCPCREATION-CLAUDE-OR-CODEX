from __future__ import annotations

import ipaddress
from typing import Any

from .catalog import Catalogs


DEVICE_TYPE_CODES = {
    "router": 0,
    "switch": 1,
    "multilayer_switch": 16,
    "pc": 8,
    "server": 9,
    "laptop": 17,
    "access_point": 7,
    "home_gateway": 33,
    "iot": 28,
    "tablet": 19,
    "smartphone": 20,
}


class ValidationError(ValueError):
    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.details = details or {}


def _normalize(text: str) -> str:
    return text.strip().lower().replace("_", "").replace("-", "")


class CatalogValidator:
    def __init__(self, catalogs: Catalogs) -> None:
        self.catalogs = catalogs
        self._devices = catalogs.devices["devices"]
        self._ports = catalogs.ports["ports"]
        self._cables = catalogs.cables["cables"]
        self._modules = catalogs.modules["modules"]
        self._alias_map = self._build_alias_map()

    def _build_alias_map(self) -> dict[str, str]:
        alias_map: dict[str, str] = {}
        for model, meta in self._devices.items():
            alias_map[_normalize(model)] = model
            for alias in meta.get("aliases", []):
                alias_map[_normalize(alias)] = model
        return alias_map

    def resolve_model(self, model_or_alias: str) -> str:
        resolved = self._alias_map.get(_normalize(model_or_alias))
        if not resolved:
            raise ValidationError(
                "unknown_device_model",
                f"Unknown device model: {model_or_alias}",
                {"requested": model_or_alias, "available_models": sorted(self._devices.keys())},
            )
        return resolved

    def get_device_meta(self, model: str) -> dict[str, Any]:
        return self._devices[self.resolve_model(model)]

    def validate_device_name(self, device_name: str) -> str:
        name = device_name.strip()
        if not name:
            raise ValidationError("invalid_device_name", "Device name must not be empty")
        return name

    def ensure_device_name_available(self, device_name: str, topology: dict[str, Any]) -> None:
        existing = [device["name"] for device in topology.get("devices", [])]
        if device_name in existing:
            raise ValidationError(
                "duplicate_device_name",
                f"Device name already exists: {device_name}",
                {"device_name": device_name, "existing_device_names": existing},
            )

    def ensure_device_name_present_once(self, device_name: str, topology: dict[str, Any]) -> dict[str, Any]:
        matches = [device for device in topology.get("devices", []) if device.get("name") == device_name]
        if len(matches) == 0:
            raise ValidationError("device_not_found", f"Device not found: {device_name}", {"device_name": device_name})
        if len(matches) > 1:
            raise ValidationError(
                "duplicate_device_name",
                f"Multiple devices share the name {device_name}",
                {"device_name": device_name, "match_count": len(matches)},
            )
        return matches[0]

    def validate_port(self, model: str, port_name: str) -> str:
        device_meta = self.get_device_meta(model)
        port_catalog_name = device_meta["ports_catalog"]
        allowed_ports = self._ports[port_catalog_name]
        if port_name not in allowed_ports:
            raise ValidationError(
                "unknown_port",
                f"Unknown port {port_name} for model {model}",
                {"model": model, "requested_port": port_name, "available_ports": allowed_ports},
            )
        return port_name

    def get_ports_for_model(self, model: str) -> list[str]:
        device_meta = self.get_device_meta(model)
        port_catalog_name = device_meta["ports_catalog"]
        return [str(port_name) for port_name in self._ports[port_catalog_name]]

    def get_base_ports_for_model(self, model: str) -> list[str]:
        device_meta = self.get_device_meta(model)
        base_ports = device_meta.get("base_ports")
        if base_ports:
            return [str(port_name) for port_name in base_ports]
        return self.get_ports_for_model(model)

    def get_module_meta(self, module_id: str) -> dict[str, Any] | None:
        return self._modules.get(str(module_id).strip())

    def validate_cable(self, cable_type: str) -> str:
        if cable_type not in self._cables:
            raise ValidationError(
                "unknown_cable_type",
                f"Unknown cable type: {cable_type}",
                {"requested": cable_type, "available_cables": sorted(self._cables.keys())},
            )
        return cable_type

    def validate_cli_capability(self, model: str) -> None:
        meta = self.get_device_meta(model)
        if not meta.get("supports_cli", False):
            raise ValidationError("cli_not_supported", f"Model {model} does not support CLI", {"model": model})

    def validate_device_position(self, value: Any, axis: str) -> float:
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise ValidationError("invalid_coordinate", f"Invalid {axis} coordinate", {"axis": axis, "value": value}) from exc
        return number

    def validate_module_plan(self, model: str, modules: Any) -> list[dict[str, Any]]:
        if modules is None:
            return []
        if not isinstance(modules, list):
            raise ValidationError("invalid_module_plan", "physical_modules must be an array")
        validated: list[dict[str, Any]] = []
        used_slots: set[int] = set()
        device_meta = self.get_device_meta(model)
        allowed_modules = device_meta.get("supported_modules")
        for item in modules:
            if not isinstance(item, dict):
                raise ValidationError("invalid_module_plan", "Each physical module entry must be an object")
            module_id = str(item.get("module_id", "")).strip()
            if not module_id:
                raise ValidationError("invalid_module_plan", "module_id is required for each physical module entry")
            try:
                slot_index = int(item.get("slot_index"))
            except (TypeError, ValueError) as exc:
                raise ValidationError("invalid_module_plan", "slot_index must be an integer", {"module_id": module_id}) from exc
            if slot_index < 0:
                raise ValidationError("invalid_module_plan", "slot_index must be >= 0", {"module_id": module_id, "slot_index": slot_index})
            if slot_index in used_slots:
                raise ValidationError("duplicate_module_slot", f"Duplicate module slot index: {slot_index}", {"slot_index": slot_index})
            if module_id not in {"remove_only", "none"} and allowed_modules is not None and module_id not in allowed_modules:
                raise ValidationError(
                    "unsupported_module",
                    f"Module {module_id} is not allowed for model {model}",
                    {"model": model, "module_id": module_id, "supported_modules": allowed_modules},
                )
            used_slots.add(slot_index)
            validated.append({
                "module_id": module_id,
                "slot_index": slot_index,
                "remove_existing": bool(item.get("remove_existing", True)),
            })
        return validated


def validate_ipv4(value: str, field_name: str) -> str:
    try:
        ipaddress.IPv4Address(value)
    except ipaddress.AddressValueError as exc:
        raise ValidationError("invalid_ipv4", f"Invalid IPv4 value for {field_name}: {value}", {"field": field_name, "value": value}) from exc
    return value


def validate_subnet_mask(value: str) -> str:
    try:
        ipaddress.IPv4Network(f"0.0.0.0/{value}")
    except Exception as exc:  # noqa: BLE001
        raise ValidationError("invalid_subnet_mask", f"Invalid subnet mask: {value}", {"value": value}) from exc
    return value


def validate_cli_mode(value: str) -> str:
    mode = value.strip().lower()
    if mode not in {"exec", "config"}:
        raise ValidationError("invalid_cli_mode", f"Unsupported CLI mode: {value}", {"allowed_modes": ["exec", "config"]})
    return mode
