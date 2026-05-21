from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from typing import Any

from .advanced import (
    ACLApplicationSpec,
    ACLRuleSpec,
    ACLSpec,
    AccessPortSpec,
    DHCPPoolSpec,
    RouterSubinterfaceSpec,
    TrunkPortSpec,
    VLANSpec,
    build_acl_config,
    build_dhcp_pool_config,
    build_router_on_a_stick_config,
    build_vlan_switch_config,
)
from .module_selection import plan_device_modules
from .topology_layout import build_topology_layout
from .validation import CatalogValidator, ValidationError, validate_ipv4, validate_subnet_mask


def build_topology_package_from_spec(spec: dict[str, Any], validator: CatalogValidator) -> dict[str, Any]:
    spec_name = str(spec.get("name") or "generated_topology").strip()
    domain = str(spec.get("domain") or "local").strip()
    layout = build_topology_layout(
        area_specs=[dict(item) for item in spec.get("areas", [])],
        device_specs=[dict(item) for item in spec.get("devices", [])],
        planner=dict(spec.get("layout", {})),
    )
    devices = [dict(item) for item in layout["devices"]]
    areas = [dict(item) for item in layout["areas"]]
    device_map = {device["name"]: device for device in devices}
    resolved_models = _resolve_device_models(devices, validator)
    expanded_links = _expand_link_specs(spec.get("links", []))
    _apply_module_selection(devices, expanded_links, resolved_models, validator)
    assigned_links = _assign_ports_to_links(expanded_links, device_map, resolved_models, validator)
    runtime_operations = _build_runtime_operations(devices, assigned_links, resolved_models, validator)
    runtime_profile = _build_runtime_profile(
        spec_name=spec_name,
        domain=domain,
        spec=spec,
        devices=devices,
        areas=areas,
        resolved_models=resolved_models,
    )
    return {
        "name": spec_name,
        "input_spec": deepcopy(spec),
        "runtime_profile": runtime_profile,
        "runtime_operations": runtime_operations,
        "resolved_links": assigned_links,
        "resolved_devices": devices,
        "warnings": _build_warnings(devices, resolved_models),
        "execution_scope": {
            "supported": [
                "generated device placement",
                "generated candidate-device placement",
                "generated link expansion",
                "automatic port assignment for validated models",
                "per-role host/router/switch/l3-switch config templates",
                "wireless profile generation",
                "iot profile generation",
                "canvas generation",
            ],
            "partial": [
                "wireless AP/client live configuration depends on PT runtime support",
                "iot registration depends on PT runtime support",
                "candidate-device linking requires explicit or user-provided port hints when model is not catalog-validated",
            ],
        },
    }


def _resolve_device_models(devices: list[dict[str, Any]], validator: CatalogValidator) -> dict[str, str | None]:
    resolved: dict[str, str | None] = {}
    for device in devices:
        model = device.get("model")
        if not model:
            resolved[device["name"]] = None
            continue
        try:
            resolved[device["name"]] = validator.resolve_model(str(model))
        except ValidationError:
            if device.get("candidate_models") and device.get("candidate_type_codes"):
                resolved[device["name"]] = None
            else:
                raise
    return resolved


def _expand_link_specs(link_specs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    expanded: list[dict[str, Any]] = []
    for link_spec in link_specs:
        topology = str(link_spec.get("topology") or "direct").strip().lower()
        if topology == "direct":
            expanded.append(dict(link_spec))
            continue
        if topology == "star":
            hub = str(link_spec["hub"]).strip()
            for member in link_spec.get("members", []):
                item = dict(link_spec)
                item["left_device"] = hub
                item["right_device"] = str(member).strip()
                expanded.append(item)
            continue
        if topology == "chain":
            members = [str(item).strip() for item in link_spec.get("members", [])]
            for left_name, right_name in zip(members, members[1:]):
                item = dict(link_spec)
                item["left_device"] = left_name
                item["right_device"] = right_name
                expanded.append(item)
            continue
        raise ValidationError("unsupported_link_topology", f"Unsupported link topology: {topology}")
    return expanded


def _assign_ports_to_links(
    links: list[dict[str, Any]],
    device_map: dict[str, dict[str, Any]],
    resolved_models: dict[str, str | None],
    validator: CatalogValidator,
) -> list[dict[str, Any]]:
    assigned: list[dict[str, Any]] = []
    used_ports: dict[str, set[str]] = defaultdict(set)
    for link in links:
        left_name = str(link["left_device"]).strip()
        right_name = str(link["right_device"]).strip()
        left_device = _require_device(device_map, left_name)
        right_device = _require_device(device_map, right_name)
        left_port = _choose_port(
            device=left_device,
            resolved_model=resolved_models.get(left_name),
            validator=validator,
            used_ports=used_ports[left_name],
            explicit_port=link.get("left_port"),
            preference=link.get("left_port_preference"),
        )
        right_port = _choose_port(
            device=right_device,
            resolved_model=resolved_models.get(right_name),
            validator=validator,
            used_ports=used_ports[right_name],
            explicit_port=link.get("right_port"),
            preference=link.get("right_port_preference"),
        )
        used_ports[left_name].add(left_port)
        used_ports[right_name].add(right_port)
        cable_type = validator.validate_cable(str(link.get("link_type") or link.get("cable_type") or "copper_straight_through"))
        assigned.append(
            {
                "left_device": left_name,
                "left_port": left_port,
                "left_model": resolved_models.get(left_name),
                "right_device": right_name,
                "right_port": right_port,
                "right_model": resolved_models.get(right_name),
                "cable_type": cable_type,
                "auto_activate": bool(link.get("auto_activate", True)),
            }
        )
    return assigned


def _apply_module_selection(
    devices: list[dict[str, Any]],
    expanded_links: list[dict[str, Any]],
    resolved_models: dict[str, str | None],
    validator: CatalogValidator,
) -> None:
    links_by_device: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for link in expanded_links:
        left_name = str(link["left_device"]).strip()
        right_name = str(link["right_device"]).strip()
        links_by_device[left_name].append(
            {
                "peer_device": right_name,
                "explicit_port": link.get("left_port"),
                "port_preference": link.get("left_port_preference"),
                "link_type": link.get("link_type") or link.get("cable_type"),
            }
        )
        links_by_device[right_name].append(
            {
                "peer_device": left_name,
                "explicit_port": link.get("right_port"),
                "port_preference": link.get("right_port_preference"),
                "link_type": link.get("link_type") or link.get("cable_type"),
            }
        )

    for device in devices:
        resolved_model = resolved_models.get(device["name"])
        module_profile = plan_device_modules(
            device=device,
            resolved_model=resolved_model,
            incident_links=links_by_device.get(device["name"], []),
            validator=validator,
        )
        if module_profile["physical_modules"]:
            device["physical_modules"] = module_profile["physical_modules"]
        if module_profile["selected_module_ids"]:
            device["selected_module_ids"] = module_profile["selected_module_ids"]
        if module_profile["port_names"]:
            device["port_names"] = module_profile["port_names"]
        if module_profile["primary_port"] and not device.get("primary_port"):
            device["primary_port"] = module_profile["primary_port"]
        device["module_selection_mode"] = module_profile["selection_mode"]


def _require_device(device_map: dict[str, dict[str, Any]], device_name: str) -> dict[str, Any]:
    device = device_map.get(device_name)
    if not device:
        raise ValidationError("unknown_link_device", f"Unknown device in link spec: {device_name}")
    return device


def _choose_port(
    *,
    device: dict[str, Any],
    resolved_model: str | None,
    validator: CatalogValidator,
    used_ports: set[str],
    explicit_port: Any,
    preference: Any,
) -> str:
    if explicit_port not in {None, "", "auto"}:
        return str(explicit_port).strip()
    candidate_ports = []
    if device.get("port_names"):
        candidate_ports = [str(item).strip() for item in device["port_names"]]
    elif device.get("primary_port"):
        candidate_ports = [str(device["primary_port"]).strip()]
    elif resolved_model:
        candidate_ports = validator.get_ports_for_model(resolved_model)
    if not candidate_ports:
        raise ValidationError(
            "port_assignment_failed",
            f"No port catalog or explicit port data for device {device['name']}",
            {"device": device["name"]},
        )
    filtered = _filter_ports_by_preference(candidate_ports, preference)
    for port_name in filtered + [port for port in candidate_ports if port not in filtered]:
        if port_name not in used_ports:
            return port_name
    raise ValidationError(
        "port_exhausted",
        f"No available ports left for device {device['name']}",
        {"device": device["name"], "used_ports": sorted(used_ports), "candidate_ports": candidate_ports},
    )


def _filter_ports_by_preference(candidate_ports: list[str], preference: Any) -> list[str]:
    pref = str(preference or "").strip().lower()
    if not pref:
        return []
    if pref in {"gigabit", "gig", "uplink"}:
        return [port for port in candidate_ports if "GigabitEthernet" in port]
    if pref in {"fastethernet", "fast", "access"}:
        return [port for port in candidate_ports if "FastEthernet" in port]
    if pref in {"ethernet"}:
        return [port for port in candidate_ports if "Ethernet" in port]
    if pref in {"wireless", "wifi", "wlan"}:
        return [port for port in candidate_ports if "Wireless" in port]
    return []


def _build_runtime_operations(
    devices: list[dict[str, Any]],
    links: list[dict[str, Any]],
    resolved_models: dict[str, str | None],
    validator: CatalogValidator,
) -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = []
    cli_operations: list[dict[str, Any]] = []
    host_operations: list[dict[str, Any]] = []
    for device in devices:
        resolved_model = resolved_models.get(device["name"])
        _use_candidate_path = (
            device.get("candidate_models") and device.get("candidate_type_codes")
        ) or (
            resolved_model and validator.get_device_meta(resolved_model).get("category") == "iot"
        )
        if resolved_model and not _use_candidate_path:
            operations.append(
                {
                    "kind": "add_device",
                    "arguments": {
                    "device_model": resolved_model,
                    "device_name": device["name"],
                    "x": device["x"],
                    "y": device["y"],
                    "physical_modules": list(device.get("physical_modules", [])),
                    },
                }
            )
        elif _use_candidate_path:
            candidate_models = list(device["candidate_models"]) if device.get("candidate_models") else [resolved_model]
            candidate_type_codes = list(device["candidate_type_codes"]) if device.get("candidate_type_codes") else [
                validator.get_device_meta(resolved_model)["device_type_code"]
            ]
            operations.append(
                {
                    "kind": "add_candidate_device",
                    "arguments": {
                        "device_name": device["name"],
                        "x": device["x"],
                        "y": device["y"],
                        "candidate_models": candidate_models,
                        "candidate_type_codes": candidate_type_codes,
                    },
                }
            )
        cli_commands = _build_role_template_cli(device, resolved_model, links)
        if cli_commands:
            cli_operations.append(
                {
                    "kind": "send_cli_commands",
                    "arguments": {
                        "device": device["name"],
                        "device_model": resolved_model,
                        "mode": "config",
                        "commands": cli_commands,
                    },
                }
            )
        host_config = _build_host_config_operation(device, resolved_model)
        if host_config:
            host_operations.append(host_config)
    for link in links:
        if link["left_model"] and link["right_model"]:
            operations.append(
                {
                    "kind": "connect_devices",
                    "arguments": {
                        "left_device": link["left_device"],
                        "left_model": link["left_model"],
                        "left_port": link["left_port"],
                        "right_device": link["right_device"],
                        "right_model": link["right_model"],
                        "right_port": link["right_port"],
                        "cable_type": link["cable_type"],
                        "auto_activate": link["auto_activate"],
                    },
                }
            )
        else:
            operations.append(
                {
                    "kind": "connect_candidate_devices",
                    "arguments": {
                        "left_device": link["left_device"],
                        "left_port": link["left_port"],
                        "right_device": link["right_device"],
                        "right_port": link["right_port"],
                        "cable_type": link["cable_type"],
                        "auto_activate": link["auto_activate"],
                    },
                }
            )
    operations.extend(cli_operations)
    operations.extend(host_operations)
    return operations


def _build_role_template_cli(device: dict[str, Any], resolved_model: str | None, links: list[dict[str, Any]]) -> list[str]:
    if not resolved_model:
        return []
    config = dict(device.get("config") or {})
    role_template = str(device.get("role_template") or "").strip().lower()
    if role_template in {"switch", "l2_switch"}:
        return _build_switch_template_commands(device, config, links)
    if role_template in {"l3_switch", "multilayer_switch"}:
        return _build_l3_switch_template_commands(device, config, links)
    if role_template in {"router", "edge_router"}:
        return _build_router_template_commands(device, config)
    return []


def _build_switch_template_commands(device: dict[str, Any], config: dict[str, Any], links: list[dict[str, Any]]) -> list[str]:
    vlans = [_parse_vlan(item) for item in config.get("vlans", [])]
    access_ports = _build_access_port_specs(device["name"], config, links)
    trunk_ports = _build_trunk_port_specs(device["name"], config, links)
    management = dict(config.get("management") or {})
    commands = build_vlan_switch_config(
        hostname=device["name"],
        vlans=vlans,
        access_ports=access_ports,
        trunk_ports=trunk_ports,
        management_ip=management.get("ip_address"),
        management_mask=management.get("subnet_mask"),
        management_gateway=management.get("default_gateway"),
        management_vlan_id=management.get("vlan_id"),
    )
    return _strip_cli_wrapper(commands, device["name"])


def _build_l3_switch_template_commands(device: dict[str, Any], config: dict[str, Any], links: list[dict[str, Any]]) -> list[str]:
    commands = _build_switch_template_commands(device, config, links)
    result = ["ip routing"]
    for svi in config.get("svis", []):
        interface_name = f"interface vlan {int(svi['vlan_id'])}"
        result.extend([
            interface_name,
            f"ip address {validate_ipv4(str(svi['ip_address']), 'ip_address')} {validate_subnet_mask(str(svi['subnet_mask']))}",
        ])
        if svi.get("helper_address"):
            result.append(f"ip helper-address {validate_ipv4(str(svi['helper_address']), 'helper_address')}")
        if svi.get("acl_in"):
            result.append(f"ip access-group {str(svi['acl_in']).strip()} in")
        if svi.get("acl_out"):
            result.append(f"ip access-group {str(svi['acl_out']).strip()} out")
        result.append("no shutdown")
    for interface in config.get("routed_interfaces", []):
        result.extend([
            f"interface {str(interface['interface_name']).strip()}",
            "no switchport",
            f"ip address {validate_ipv4(str(interface['ip_address']), 'ip_address')} {validate_subnet_mask(str(interface['subnet_mask']))}",
            "no shutdown",
        ])
    result.extend(_build_static_route_commands(config))
    result.extend(_build_acl_template_commands(config))
    return commands[:1] + result + commands[1:]


def _build_router_template_commands(device: dict[str, Any], config: dict[str, Any]) -> list[str]:
    result = [f"hostname {device['name']}", "no ip domain-lookup"]
    for interface in config.get("interfaces", []):
        result.append(f"interface {str(interface['interface_name']).strip()}")
        if interface.get("description"):
            result.append(f"description {str(interface['description']).strip()}")
        result.append(f"ip address {validate_ipv4(str(interface['ip_address']), 'ip_address')} {validate_subnet_mask(str(interface['subnet_mask']))}")
        if interface.get("nat_inside"):
            result.append("ip nat inside")
        if interface.get("nat_outside"):
            result.append("ip nat outside")
        result.append("no shutdown")
    subinterfaces = [_parse_subinterface(item) for item in config.get("subinterfaces", [])]
    if subinterfaces:
        result.extend(build_router_on_a_stick_config(device["name"], subinterfaces)[3:-2])
    dhcp_pools = [_parse_dhcp_pool(item) for item in config.get("dhcp_pools", [])]
    if dhcp_pools:
        result.extend(build_dhcp_pool_config(dhcp_pools))
    result.extend(_build_static_route_commands(config))
    nat = dict(config.get("nat") or {})
    if nat:
        result.append(f"access-list {int(nat.get('acl_number', 1))} permit {str(nat['inside_network']).strip()} {str(nat['wildcard']).strip()}")
        result.append(
            f"ip nat inside source list {int(nat.get('acl_number', 1))} interface {str(nat['outside_interface']).strip()} overload"
        )
    result.extend(_build_acl_template_commands(config))
    return result


def _build_static_route_commands(config: dict[str, Any]) -> list[str]:
    commands: list[str] = []
    for route in config.get("static_routes", []):
        commands.append(
            f"ip route {str(route['network']).strip()} {validate_subnet_mask(str(route['subnet_mask']))} {validate_ipv4(str(route['next_hop']), 'next_hop')}"
        )
    return commands


def _build_acl_template_commands(config: dict[str, Any]) -> list[str]:
    acl_specs = [_parse_acl(item) for item in config.get("acls", [])]
    if not acl_specs:
        return []
    return build_acl_config(acl_specs)


def _build_access_port_specs(device_name: str, config: dict[str, Any], links: list[dict[str, Any]]) -> list[AccessPortSpec]:
    specs: list[AccessPortSpec] = []
    for entry in config.get("access_ports", []):
        interface_name = entry.get("interface_name")
        if not interface_name and entry.get("target_device"):
            interface_name = _find_link_port(device_name, str(entry["target_device"]).strip(), links)
        if not interface_name:
            raise ValidationError("missing_access_port", f"Missing access port/interface mapping for {device_name}")
        specs.append(
            AccessPortSpec(
                interface_name=str(interface_name).strip(),
                vlan_id=int(entry["vlan_id"]),
                description=str(entry.get("description") or entry.get("target_device") or "").strip(),
            )
        )
    return specs


def _build_trunk_port_specs(device_name: str, config: dict[str, Any], links: list[dict[str, Any]]) -> list[TrunkPortSpec]:
    specs: list[TrunkPortSpec] = []
    for entry in config.get("trunk_ports", []):
        interface_name = entry.get("interface_name")
        if not interface_name and entry.get("target_device"):
            interface_name = _find_link_port(device_name, str(entry["target_device"]).strip(), links)
        if not interface_name:
            raise ValidationError("missing_trunk_port", f"Missing trunk port/interface mapping for {device_name}")
        specs.append(
            TrunkPortSpec(
                interface_name=str(interface_name).strip(),
                allowed_vlans=[int(value) for value in entry["allowed_vlans"]],
                native_vlan=int(entry["native_vlan"]) if entry.get("native_vlan") is not None else None,
                description=str(entry.get("description") or entry.get("target_device") or "").strip(),
            )
        )
    return specs


def _find_link_port(local_device: str, remote_device: str, links: list[dict[str, Any]]) -> str:
    for link in links:
        if link["left_device"] == local_device and link["right_device"] == remote_device:
            return str(link["left_port"])
        if link["right_device"] == local_device and link["left_device"] == remote_device:
            return str(link["right_port"])
    raise ValidationError("missing_link_for_port_lookup", f"No generated link between {local_device} and {remote_device}")


def _build_host_config_operation(device: dict[str, Any], resolved_model: str | None) -> dict[str, Any] | None:
    if not resolved_model:
        return None
    role_template = str(device.get("role_template") or "").strip().lower()
    config = dict(device.get("config") or {})
    if role_template not in {"host", "server", "pc", "laptop"} and not config.get("ip_mode"):
        return None
    ip_mode = str(config.get("ip_mode") or "dhcp").strip().lower()
    arguments: dict[str, Any] = {
        "device_name": device["name"],
        "device_model": resolved_model,
        "port": str(config.get("port") or device.get("primary_port") or "FastEthernet0"),
    }
    if ip_mode == "dhcp":
        arguments["dhcp"] = True
    else:
        arguments["ip_address"] = validate_ipv4(str(config["ip_address"]), "ip_address")
        arguments["subnet_mask"] = validate_subnet_mask(str(config["subnet_mask"]))
        if config.get("default_gateway"):
            arguments["default_gateway"] = validate_ipv4(str(config["default_gateway"]), "default_gateway")
        if config.get("dns_server"):
            arguments["dns_server"] = validate_ipv4(str(config["dns_server"]), "dns_server")
    return {"kind": "configure_pc_ip", "arguments": arguments}


def _build_runtime_profile(
    *,
    spec_name: str,
    domain: str,
    spec: dict[str, Any],
    devices: list[dict[str, Any]],
    areas: list[dict[str, Any]],
    resolved_models: dict[str, str | None],
) -> dict[str, Any]:
    area_name_map = {area["area_id"]: area["name"] for area in areas}
    area_key_map = {area["area_id"]: area["area_key"] for area in areas}
    profile = {
        "name": spec_name,
        "domain": domain,
        "vlans": deepcopy(spec.get("vlans", [])),
        "servers": deepcopy(spec.get("servers", {})),
        "wireless": {"access_points": [], "clients": []},
        "iot_devices": [],
        "canvas": {"areas": []},
        "validation": deepcopy(spec.get("validation", {})),
    }
    for area in areas:
        note_lines = area.get("note_lines") or [
            f"AREA: {area['name']}",
            f"AREA ID: {area['area_id']}",
            "Devices: " + ", ".join(area["device_names"]) if area["device_names"] else "Devices: None",
        ]
        profile["canvas"]["areas"].append(
            {
                "name": area["name"],
                "start_x": area["start_x"],
                "start_y": area["start_y"],
                "end_x": area["end_x"],
                "end_y": area["end_y"],
                "note_x": area["note_x"],
                "note_y": area["note_y"],
                "layer": area["layer"],
                "note_layer": area["note_layer"],
                "color": area["color"],
                "device_names": list(area["device_names"]),
                "note_lines": note_lines,
            }
        )
    for device in devices:
        role_template = str(device.get("role_template") or "").strip().lower()
        area_name = area_name_map.get(device.get("area_id"), device.get("area_name") or device.get("area_key"))
        if role_template == "access_point":
            profile["wireless"]["access_points"].append(
                {
                    "name": device["name"],
                    "ssid": str(device.get("ssid") or ""),
                    "password": str(device.get("password") or ""),
                    "switch_name": device.get("switch_name"),
                    "switch_port": device.get("switch_port"),
                    "x": device["x"],
                    "y": device["y"],
                    "candidate_type_codes": deepcopy(device.get("candidate_type_codes", [])),
                    "candidate_models": deepcopy(device.get("candidate_models", [device.get("model")] if device.get("model") else [])),
                    "area_name": area_name,
                }
            )
        elif role_template == "wireless_client":
            profile["wireless"]["clients"].append(
                {
                    "name": device["name"],
                    "preferred_ssid": str(device.get("preferred_ssid") or ""),
                    "password": str(device.get("password") or ""),
                    "x": device["x"],
                    "y": device["y"],
                    "candidate_type_codes": deepcopy(device.get("candidate_type_codes", [])),
                    "candidate_models": deepcopy(device.get("candidate_models", [device.get("model")] if device.get("model") else [])),
                    "area_name": area_name,
                }
            )
        elif role_template in {"iot_endpoint", "iot_device"}:
            profile["iot_devices"].append(
                {
                    "name": device["name"],
                    "kind": str(device.get("kind") or device.get("model") or "IoT Device"),
                    "interface_name": str(device.get("interface_name") or (device.get("config") or {}).get("interface_name") or "Wireless0"),
                    "ip_mode": str((device.get("config") or {}).get("ip_mode") or "dhcp"),
                    "ip_address": (device.get("config") or {}).get("ip_address"),
                    "subnet_mask": (device.get("config") or {}).get("subnet_mask"),
                    "default_gateway": (device.get("config") or {}).get("default_gateway"),
                    "dns_server": (device.get("config") or {}).get("dns_server"),
                    "preferred_ssid": str(device.get("preferred_ssid") or (device.get("config") or {}).get("preferred_ssid") or ""),
                    "password": str(device.get("password") or (device.get("config") or {}).get("password") or ""),
                    "registration_mode": str(device.get("registration_mode") or (device.get("config") or {}).get("registration_mode") or "remote_server"),
                    "registration_server": str(device.get("registration_server") or (device.get("config") or {}).get("registration_server") or ""),
                    "registration_ip": str(device.get("registration_ip") or (device.get("config") or {}).get("registration_ip") or ""),
                    "registration_username": str(device.get("registration_username") or (device.get("config") or {}).get("registration_username") or ""),
                    "registration_password": str(device.get("registration_password") or (device.get("config") or {}).get("registration_password") or ""),
                    "x": device["x"],
                    "y": device["y"],
                    "candidate_type_codes": deepcopy(device.get("candidate_type_codes", [])),
                    "candidate_models": deepcopy(device.get("candidate_models", [device.get("model")] if device.get("model") else [])),
                    "area_name": area_name,
                }
            )
        if role_template in {"switch", "l2_switch", "l3_switch", "multilayer_switch", "router", "edge_router"}:
            device.setdefault("config", {})
        if not device.get("area_name"):
            device["area_name"] = area_name
        if not device.get("area_key"):
            device["area_key"] = area_key_map.get(device.get("area_id"))
        device["resolved_model"] = resolved_models.get(device["name"])
    return profile


def _build_warnings(devices: list[dict[str, Any]], resolved_models: dict[str, str | None]) -> list[str]:
    warnings: list[str] = []
    for device in devices:
        if resolved_models.get(device["name"]) is None and not (device.get("candidate_models") and device.get("candidate_type_codes")):
            warnings.append(f"Device {device['name']} has no validated model and no candidate models/type codes.")
    return sorted(set(warnings))


def _parse_vlan(item: dict[str, Any]) -> VLANSpec:
    return VLANSpec(
        vlan_id=int(item["vlan_id"]),
        name=str(item["name"]).strip(),
        network=str(item["network"]).strip(),
        subnet_mask=validate_subnet_mask(str(item["subnet_mask"])),
        gateway=validate_ipv4(str(item["gateway"]), "gateway"),
    )


def _parse_subinterface(item: dict[str, Any]) -> RouterSubinterfaceSpec:
    return RouterSubinterfaceSpec(
        parent_interface=str(item["parent_interface"]).strip(),
        vlan_id=int(item["vlan_id"]),
        ip_address=validate_ipv4(str(item["ip_address"]), "ip_address"),
        subnet_mask=validate_subnet_mask(str(item["subnet_mask"])),
        description=str(item.get("description") or "").strip(),
        native_vlan=bool(item.get("native_vlan", False)),
    )


def _parse_dhcp_pool(item: dict[str, Any]) -> DHCPPoolSpec:
    return DHCPPoolSpec(
        name=str(item["name"]).strip(),
        network=str(item["network"]).strip(),
        subnet_mask=validate_subnet_mask(str(item["subnet_mask"])),
        default_router=validate_ipv4(str(item["default_router"]), "default_router"),
        dns_server=validate_ipv4(str(item["dns_server"]), "dns_server"),
        domain_name=str(item.get("domain_name")).strip() if item.get("domain_name") else None,
        excluded_ranges=[
            (
                validate_ipv4(str(entry["start"]), "excluded_start"),
                validate_ipv4(str(entry.get("end", entry["start"])), "excluded_end"),
            )
            for entry in item.get("excluded_ranges", [])
        ],
    )


def _parse_acl(item: dict[str, Any]) -> ACLSpec:
    return ACLSpec(
        name=str(item["name"]).strip(),
        acl_type=str(item["acl_type"]).strip(),
        rules=[
            ACLRuleSpec(
                action=str(rule["action"]).strip(),
                protocol=str(rule.get("protocol", "ip")).strip(),
                source=str(rule.get("source", "any")).strip(),
                source_wildcard=str(rule.get("source_wildcard")).strip() if rule.get("source_wildcard") else None,
                source_operator=str(rule.get("source_operator")).strip() if rule.get("source_operator") else None,
                source_port=str(rule.get("source_port")).strip() if rule.get("source_port") else None,
                destination=str(rule.get("destination", "any")).strip(),
                destination_wildcard=str(rule.get("destination_wildcard")).strip() if rule.get("destination_wildcard") else None,
                destination_operator=str(rule.get("destination_operator")).strip() if rule.get("destination_operator") else None,
                destination_port=str(rule.get("destination_port")).strip() if rule.get("destination_port") else None,
                remark=str(rule.get("remark")).strip() if rule.get("remark") else None,
            )
            for rule in item.get("rules", [])
        ],
        applications=[
            ACLApplicationSpec(
                interface_name=str(application["interface_name"]).strip(),
                direction=str(application["direction"]).strip(),
            )
            for application in item.get("applications", [])
        ],
    )


def _strip_cli_wrapper(commands: list[str], hostname: str) -> list[str]:
    result = list(commands)
    if result[:3] == ["enable", "configure terminal", f"hostname {hostname}"]:
        result = result[2:]
    if result[-2:] == ["end", "write memory"]:
        result = result[:-2]
    return result
