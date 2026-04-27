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
