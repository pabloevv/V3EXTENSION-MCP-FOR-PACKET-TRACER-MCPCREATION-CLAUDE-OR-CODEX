from __future__ import annotations

from dataclasses import asdict, dataclass, field
from ipaddress import IPv4Address, IPv4Network
from typing import Any

from .catalog import Catalogs
from .validation import ValidationError, validate_ipv4, validate_subnet_mask


def wildcard_from_subnet_mask(mask: str) -> str:
    validate_subnet_mask(mask)
    octets = [int(part) for part in mask.split(".")]
    return ".".join(str(255 - part) for part in octets)


@dataclass(frozen=True)
class VLANSpec:
    vlan_id: int
    name: str
    network: str
    subnet_mask: str
    gateway: str


@dataclass(frozen=True)
class AccessPortSpec:
    interface_name: str
    vlan_id: int
    description: str = ""


@dataclass(frozen=True)
class TrunkPortSpec:
    interface_name: str
    allowed_vlans: list[int]
    native_vlan: int | None = None
    description: str = ""


@dataclass(frozen=True)
class RouterSubinterfaceSpec:
    parent_interface: str
    vlan_id: int
    ip_address: str
    subnet_mask: str
    description: str = ""
    native_vlan: bool = False

    @property
    def interface_name(self) -> str:
        return f"{self.parent_interface}.{self.vlan_id}"


@dataclass(frozen=True)
class DHCPPoolSpec:
    name: str
    network: str
    subnet_mask: str
    default_router: str
    dns_server: str
    domain_name: str | None = None
    excluded_ranges: list[tuple[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class ACLRuleSpec:
    action: str
    protocol: str = "ip"
    source: str = "any"
    source_wildcard: str | None = None
    source_operator: str | None = None
    source_port: str | None = None
    destination: str = "any"
    destination_wildcard: str | None = None
    destination_operator: str | None = None
    destination_port: str | None = None
    remark: str | None = None


@dataclass(frozen=True)
class ACLApplicationSpec:
    interface_name: str
    direction: str


@dataclass(frozen=True)
class ACLSpec:
    name: str
    acl_type: str
    rules: list[ACLRuleSpec]
    applications: list[ACLApplicationSpec] = field(default_factory=list)


@dataclass(frozen=True)
class WirelessSpec:
    ssid: str
    password: str
    vlan_id: int
    security_mode: str = "WPA2 Personal"
    encryption: str = "AES"
    network_mode: str = "Mixed"


@dataclass(frozen=True)
class IoTDeviceSpec:
    device_type: str
    name: str
    vlan_id: int
    supported: bool = False


@dataclass(frozen=True)
class TopologyTemplateSpec:
    name: str
    description: str
    devices: list[dict[str, Any]]
    links: list[dict[str, Any]]
    vlans: list[VLANSpec]
    router_subinterfaces: list[RouterSubinterfaceSpec]
    dhcp_pools: list[DHCPPoolSpec]
    acls: list[ACLSpec]
    wireless: WirelessSpec | None
    iot_devices: list[IoTDeviceSpec]
    validation_commands: dict[str, list[str]]
    capabilities: dict[str, Any]
    execution_supported: bool
    warnings: list[str]


def build_vlan_switch_config(
    hostname: str,
    vlans: list[VLANSpec],
    access_ports: list[AccessPortSpec],
    trunk_ports: list[TrunkPortSpec],
    management_ip: str | None = None,
    management_mask: str | None = None,
    management_gateway: str | None = None,
    management_vlan_id: int | None = None,
) -> list[str]:
    commands = ["enable", "configure terminal", f"hostname {hostname}"]
    for vlan in vlans:
        commands.extend([f"vlan {vlan.vlan_id}", f"name {vlan.name}", "exit"])
    for port in access_ports:
        commands.extend([f"interface {port.interface_name}"])
        if port.description:
            commands.append(f"description {port.description}")
        commands.extend([
            "switchport mode access",
            f"switchport access vlan {port.vlan_id}",
            "spanning-tree portfast",
            "exit",
        ])
    for trunk in trunk_ports:
        commands.extend([f"interface {trunk.interface_name}"])
        if trunk.description:
            commands.append(f"description {trunk.description}")
        commands.extend([
            "switchport mode trunk",
            f"switchport trunk allowed vlan {','.join(str(vlan_id) for vlan_id in trunk.allowed_vlans)}",
        ])
        if trunk.native_vlan is not None:
            commands.append(f"switchport trunk native vlan {trunk.native_vlan}")
        commands.append("exit")
    if management_ip and management_mask and management_vlan_id is not None:
        commands.extend([
            f"interface vlan {management_vlan_id}",
            f"ip address {management_ip} {management_mask}",
            "no shutdown",
            "exit",
        ])
        if management_gateway:
            commands.append(f"ip default-gateway {management_gateway}")
    commands.extend(["end", "write memory"])
    return commands


def build_router_on_a_stick_config(hostname: str, subinterfaces: list[RouterSubinterfaceSpec]) -> list[str]:
    if not subinterfaces:
        return []
    parent_interface = subinterfaces[0].parent_interface
    commands = [
        "enable",
        "configure terminal",
        f"hostname {hostname}",
        f"interface {parent_interface}",
        "no shutdown",
        "exit",
    ]
    for spec in subinterfaces:
        commands.append(f"interface {spec.interface_name}")
        if spec.description:
            commands.append(f"description {spec.description}")
        encapsulation = f"encapsulation dot1Q {spec.vlan_id}"
        if spec.native_vlan:
            encapsulation += " native"
        commands.extend([
            encapsulation,
            f"ip address {spec.ip_address} {spec.subnet_mask}",
            "exit",
        ])
    commands.extend(["end", "write memory"])
    return commands


def build_dhcp_pool_config(pools: list[DHCPPoolSpec]) -> list[str]:
    commands = ["enable", "configure terminal"]
    for pool in pools:
        for start_ip, end_ip in pool.excluded_ranges:
            commands.append(f"ip dhcp excluded-address {start_ip} {end_ip}")
        commands.extend([
            f"ip dhcp pool {pool.name}",
            f"network {pool.network} {pool.subnet_mask}",
            f"default-router {pool.default_router}",
            f"dns-server {pool.dns_server}",
        ])
        if pool.domain_name:
            commands.append(f"domain-name {pool.domain_name}")
        commands.append("exit")
    commands.extend(["end", "write memory"])
    return commands


def build_acl_config(acls: list[ACLSpec]) -> list[str]:
    commands = ["enable", "configure terminal"]
    for acl in acls:
        if acl.acl_type not in {"standard", "extended"}:
            raise ValidationError("invalid_acl_type", f"Unsupported ACL type: {acl.acl_type}")
        commands.append(f"ip access-list {acl.acl_type} {acl.name}")
        for rule in acl.rules:
            if rule.remark:
                commands.append(f"remark {rule.remark}")
                continue
            commands.append(render_acl_rule(acl.acl_type, rule))
        commands.append("exit")
        for application in acl.applications:
            commands.extend([
                f"interface {application.interface_name}",
                f"ip access-group {acl.name} {application.direction}",
                "exit",
            ])
    commands.extend(["end", "write memory"])
    return commands


def render_acl_rule(acl_type: str, rule: ACLRuleSpec) -> str:
    if acl_type == "standard":
        return f"{rule.action} {render_acl_endpoint(rule.source, rule.source_wildcard)}"
    source = render_acl_endpoint(rule.source, rule.source_wildcard, rule.source_operator, rule.source_port)
    destination = render_acl_endpoint(rule.destination, rule.destination_wildcard, rule.destination_operator, rule.destination_port)
    return f"{rule.action} {rule.protocol} {source} {destination}"


def render_acl_endpoint(address: str, wildcard: str | None, operator: str | None = None, port: str | None = None) -> str:
    if address == "any":
        base = "any"
    elif "/" not in address and wildcard is None and _is_ipv4(address):
        base = f"host {address}"
    elif wildcard is not None:
        base = f"{address} {wildcard}"
    else:
        base = address
    if operator and port:
        return f"{base} {operator} {port}"
    return base


def build_validation_command_plan() -> dict[str, list[str]]:
    return {
        "router": [
            "show ip interface brief",
            "show running-config | section interface",
            "show running-config | section dhcp",
            "show ip dhcp pool",
            "show ip dhcp binding",
            "show access-lists",
            "show running-config | include access-group",
            "show ip route",
        ],
        "switch": [
            "show vlan brief",
            "show interfaces trunk",
            "show running-config",
        ],
        "end_devices": [
            "verify dhcp clients receive correct subnet",
            "verify static devices keep configured IPs",
            "verify gateways are correct",
            "verify ping success where allowed",
            "verify ping failure where ACLs block traffic",
        ],
    }


def build_campus_vlan_dhcp_acl_iot_template(catalogs: Catalogs, parameters: dict[str, Any] | None = None) -> TopologyTemplateSpec:
    params = dict(catalogs.templates["templates"]["campus_vlan_dhcp_acl_iot"]["default_parameters"])
    params.update(parameters or {})
    vlans = [
        VLANSpec(10, "ADMIN", "10.10.10.0", "255.255.255.0", "10.10.10.1"),
        VLANSpec(20, "STUDENTS", "10.10.20.0", "255.255.255.0", "10.10.20.1"),
        VLANSpec(30, "SERVERS", "10.10.30.0", "255.255.255.0", "10.10.30.1"),
        VLANSpec(40, "IOT", "10.10.40.0", "255.255.255.0", "10.10.40.1"),
        VLANSpec(99, "MANAGEMENT", "10.10.99.0", "255.255.255.0", "10.10.99.1"),
    ]
    subinterfaces = [
        RouterSubinterfaceSpec("GigabitEthernet0/0", vlan.vlan_id, vlan.gateway, vlan.subnet_mask, description=f"{vlan.name} gateway", native_vlan=(vlan.vlan_id == 99))
        for vlan in vlans
    ]
    pools = [
        DHCPPoolSpec(
            name=f"VLAN{vlan.vlan_id}_{vlan.name}_POOL",
            network=vlan.network,
            subnet_mask=vlan.subnet_mask,
            default_router=vlan.gateway,
            dns_server=str(params["dns_server"]),
            excluded_ranges=[(vlan.gateway, _nth_host(vlan.network, 20))],
        )
        for vlan in vlans
        if vlan.vlan_id in {10, 20, 40}
    ]
    acls = [
        ACLSpec(
            name="STUDENTS_RESTRICTIONS",
            acl_type="extended",
            rules=[
                ACLRuleSpec(
                    action="deny",
                    protocol="ip",
                    source="10.10.20.0",
                    source_wildcard=wildcard_from_subnet_mask("255.255.255.0"),
                    destination="10.10.30.0",
                    destination_wildcard=wildcard_from_subnet_mask("255.255.255.0"),
                ),
                ACLRuleSpec(
                    action="permit",
                    protocol="ip",
                    source="10.10.20.0",
                    source_wildcard=wildcard_from_subnet_mask("255.255.255.0"),
                    destination="any",
                ),
            ],
            applications=[ACLApplicationSpec("GigabitEthernet0/0.20", "in")],
        ),
        ACLSpec(
            name="IOT_RESTRICTIONS",
            acl_type="extended",
            rules=[
                ACLRuleSpec(
                    action="deny",
                    protocol="ip",
                    source="10.10.40.0",
                    source_wildcard=wildcard_from_subnet_mask("255.255.255.0"),
                    destination="10.10.10.0",
                    destination_wildcard=wildcard_from_subnet_mask("255.255.255.0"),
                ),
                ACLRuleSpec(
                    action="deny",
                    protocol="ip",
                    source="10.10.40.0",
                    source_wildcard=wildcard_from_subnet_mask("255.255.255.0"),
                    destination="10.10.30.0",
                    destination_wildcard=wildcard_from_subnet_mask("255.255.255.0"),
                ),
                ACLRuleSpec(
                    action="permit",
                    protocol="ip",
                    source="10.10.40.0",
                    source_wildcard=wildcard_from_subnet_mask("255.255.255.0"),
                    destination="any",
                ),
            ],
            applications=[ACLApplicationSpec("GigabitEthernet0/0.40", "in")],
        ),
    ]
    wireless = WirelessSpec(
        ssid=str(params["wireless_ssid"]),
        password=str(params["wireless_password"]),
        vlan_id=40,
    )
    iot_devices = [
        IoTDeviceSpec("smart_camera", "CAM1", 40, supported=False),
        IoTDeviceSpec("smart_light", "LIGHT1", 40, supported=False),
        IoTDeviceSpec("smart_door", "DOOR1", 40, supported=False),
    ]
    use_access_switch = bool(params.get("use_access_switch", True))
    devices = [
        {"name": "R1", "model": str(params["router_model"]), "role": "router"},
        {"name": "SW1", "model": str(params["core_switch_model"]), "role": "core_switch"},
        {"name": "SRV1", "model": "Server-PT", "role": "server", "vlan_id": 30, "ip_address": "10.10.30.10"},
        {"name": "AP1", "model": "wireless_access_point", "role": "wireless_access", "supported": False},
        {"name": "LAP1", "model": "Laptop-PT", "role": "wireless_client", "vlan_id": 40},
        {"name": "ADMIN1", "model": "PC-PT", "role": "admin_pc", "vlan_id": 10},
        {"name": "STUD1", "model": "PC-PT", "role": "student_pc", "vlan_id": 20},
        {"name": "STUD2", "model": "PC-PT", "role": "student_pc", "vlan_id": 20},
    ]
    if use_access_switch:
        devices.append({"name": "SW2", "model": str(params["access_switch_model"]), "role": "access_switch"})
    links = [
        {"left_device": "R1", "left_port": "GigabitEthernet0/0", "right_device": "SW1", "right_port": "GigabitEthernet0/1", "cable_type": "copper_straight_through"},
        {"left_device": "SW1", "left_port": "FastEthernet0/10", "right_device": "SRV1", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "SW1", "left_port": "FastEthernet0/20", "right_device": "AP1", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
    ]
    if use_access_switch:
        links.append({"left_device": "SW1", "left_port": "GigabitEthernet0/2", "right_device": "SW2", "right_port": "GigabitEthernet0/1", "cable_type": "copper_straight_through"})
    links.extend([
        {"left_device": "SW2" if use_access_switch else "SW1", "left_port": "FastEthernet0/1", "right_device": "ADMIN1", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "SW2" if use_access_switch else "SW1", "left_port": "FastEthernet0/2", "right_device": "STUD1", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
        {"left_device": "SW2" if use_access_switch else "SW1", "left_port": "FastEthernet0/3", "right_device": "STUD2", "right_port": "FastEthernet0", "cable_type": "copper_straight_through"},
    ])
    capabilities = build_capabilities()
    warnings = [
        "Wireless automation is only partially supported through the current Packet Tracer bridge.",
        "IoT device automation is not verified; plan is generated but execution support is disabled.",
        "ACL runtime verification remains limited until pt_ping is fully reliable.",
    ]
    return TopologyTemplateSpec(
        name="campus_vlan_dhcp_acl_iot",
        description="Campus router-on-a-stick topology with VLAN segmentation, DHCP pools, ACL policy, wireless, and optional IoT planning.",
        devices=devices,
        links=links,
        vlans=vlans,
        router_subinterfaces=subinterfaces,
        dhcp_pools=pools,
        acls=acls,
        wireless=wireless,
        iot_devices=iot_devices,
        validation_commands=build_validation_command_plan(),
        capabilities=capabilities,
        execution_supported=False,
        warnings=warnings,
    )


def build_advanced_resources(catalogs: Catalogs) -> dict[str, dict[str, Any]]:
    template = build_campus_vlan_dhcp_acl_iot_template(catalogs)
    resources = {
        "pt://capabilities": {
            "name": "Packet Tracer Capabilities",
            "description": "Current advanced topology automation capabilities and limitations.",
            "mimeType": "application/json",
            "text": _json_text(build_capabilities()),
        },
        "pt://wildcards": {
            "name": "Wildcard Mask Reference",
            "description": "Subnet-mask to wildcard-mask conversions used for ACL generation.",
            "mimeType": "application/json",
            "text": _json_text({
                "255.255.255.0": wildcard_from_subnet_mask("255.255.255.0"),
                "255.255.255.128": wildcard_from_subnet_mask("255.255.255.128"),
                "255.255.255.192": wildcard_from_subnet_mask("255.255.255.192"),
                "255.255.255.248": wildcard_from_subnet_mask("255.255.255.248"),
                "255.255.255.252": wildcard_from_subnet_mask("255.255.255.252"),
            }),
        },
        "pt://vlans": {
            "name": "Reusable VLAN Model",
            "description": "Default reusable VLAN model for advanced campus topologies.",
            "mimeType": "application/json",
            "text": _json_text([asdict(vlan) for vlan in template.vlans]),
        },
        "pt://dhcp-pools": {
            "name": "Reusable DHCP Pools",
            "description": "Default DHCP pools for advanced VLAN campus template.",
            "mimeType": "application/json",
            "text": _json_text([asdict(pool) for pool in template.dhcp_pools]),
        },
        "pt://acl-templates": {
            "name": "ACL Templates",
            "description": "Reusable ACL policy templates for campus segmentation.",
            "mimeType": "application/json",
            "text": _json_text([asdict(acl) for acl in template.acls]),
        },
        "pt://wireless": {
            "name": "Wireless Plan",
            "description": "Wireless segment plan and current automation support level.",
            "mimeType": "application/json",
            "text": _json_text({"wireless": asdict(template.wireless) if template.wireless else None, "supported": False}),
        },
        "pt://iot": {
            "name": "IoT Plan",
            "description": "IoT segment plan and current automation support level.",
            "mimeType": "application/json",
            "text": _json_text({"supports_iot_devices": False, "devices": [asdict(device) for device in template.iot_devices]}),
        },
        "pt://advanced-topology-templates": {
            "name": "Advanced Topology Templates",
            "description": "Reusable advanced topology templates generated by the MCP server.",
            "mimeType": "application/json",
            "text": _json_text({"templates": [_template_to_resource_payload(template)]}),
        },
    }
    return resources


def build_capabilities() -> dict[str, Any]:
    return {
        "supports_simple_static_topologies": True,
        "supports_vlans": True,
        "supports_trunks": True,
        "supports_router_on_a_stick": True,
        "supports_dhcp_pool_generation": True,
        "supports_acl_generation": True,
        "supports_wireless_plan_generation": True,
        "supports_wireless_runtime_automation": "partial",
        "supports_iot_devices": False,
        "supports_advanced_template_generation": True,
        "supports_advanced_template_runtime_execution": False,
        "supports_ping_runtime_validation": "partial",
    }


def _template_to_resource_payload(template: TopologyTemplateSpec) -> dict[str, Any]:
    return {
        "name": template.name,
        "description": template.description,
        "execution_supported": template.execution_supported,
        "capabilities": template.capabilities,
        "warnings": template.warnings,
        "device_count": len(template.devices),
        "link_count": len(template.links),
    }


def _json_text(payload: Any) -> str:
    import json

    return json.dumps(payload, ensure_ascii=True, indent=2)


def _is_ipv4(value: str) -> bool:
    try:
        IPv4Address(value)
    except Exception:  # noqa: BLE001
        return False
    return True


def _nth_host(network: str, host_index: int) -> str:
    net = IPv4Network(f"{network}/24")
    hosts = list(net.hosts())
    if host_index >= len(hosts):
        return str(hosts[-1])
    return str(hosts[host_index])
