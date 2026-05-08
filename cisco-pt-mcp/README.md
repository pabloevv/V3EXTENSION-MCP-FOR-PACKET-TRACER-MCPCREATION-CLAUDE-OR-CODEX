# cisco-pt-mcp

`cisco-pt-mcp` links Codex or Claude Code to Cisco Packet Tracer through a local Python MCP server and a PT Script Module.

## Overview

Current architecture:

`Codex / Claude Code -> MCP stdio -> Python server -> HTTP 127.0.0.1:37000 -> MCPBridge.pts -> Packet Tracer ipc`

Current state:

- MCP Bridge UI works in Packet Tracer.
- Bridge connect/disconnect works.
- `pt_check_connection` works.
- `pt_get_device_count` works.
- Phase 2 server tools added for safe topology reads and controlled mutations.

## Repository structure

```text
cisco-pt-mcp/
  .codex/config.toml
  catalogs/
  packet_tracer/
  server/
  src/server.py
  pyproject.toml
  README.md
```

Key files:

- `server/main.py`: current MCP + HTTP bridge bootstrap
- `server/http_bridge.py`: localhost bridge endpoints
- `server/toolkit.py`: MCP tool definitions and handlers
- `server/validation.py`: defensive validation
- `packet_tracer/bridge_controller.js`: PT Script Module execution adapter
- `packet_tracer/bridge_ui.html`
- `packet_tracer/bridge_ui.css`
- `packet_tracer/bridge_ui.js`

## Requirements

- Python `3.11+`
- Cisco Packet Tracer with Script Modules enabled
- MCPBridge PT Script Module installed and running

## Run the Python server

From project root:

```powershell
py -3.11 -m pip install -e .
py -3.11 -m src.server
```

Alternate if `python` is on PATH:

```powershell
python -m pip install -e .
python -m src.server
```

HTTP bridge endpoints:

- `GET /health`
- `GET /bridge/status`
- `POST /bridge/connect`
- `POST /bridge/disconnect`
- `POST /bridge/clear-log`
- `GET /queue/next`
- `POST /queue/result`
- `POST /log`

## Connecting from Codex

### Global Codex config

File: `~/.codex/config.toml`

```toml
[mcp_servers.cisco-pt-mcp]
command = "python"
args = ["-m", "src.server"]
cwd = "D:\\AA_IA_PROYECTOS\\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\\cisco-pt-mcp"
startup_timeout_sec = 20
tool_timeout_sec = 120
enabled = true
```

### Project-local Codex config

File: `.codex/config.toml`

```toml
[mcp_servers.cisco-pt-mcp]
command = "python"
args = ["-m", "src.server"]
cwd = "D:\\AA_IA_PROYECTOS\\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\\cisco-pt-mcp"
startup_timeout_sec = 20
tool_timeout_sec = 120
enabled = true
```

Project-local example already exists at `.codex/config.toml`.

### Codex verification checklist

1. Start server:

```powershell
python -m src.server
```

2. Open Packet Tracer.
3. Open `Extensions > MCP Bridge`.
4. Click `Connect`.
5. In Codex, verify:
   - Codex sees `cisco-pt-mcp`
   - Codex lists MCP tools
   - `pt_check_connection` returns `connected: true`
   - `pt_get_device_count` returns live Packet Tracer count

Expected `pt_check_connection`:

```json
{
  "status": "success",
  "message": "Bridge connection status retrieved",
  "connected": true,
  "bridge": {
    "source": "packet-tracer-ui",
    "server_url": "http://127.0.0.1:37000"
  },
  "data": {
    "connected": true,
    "bridge": {
      "source": "packet-tracer-ui",
      "server_url": "http://127.0.0.1:37000"
    }
  }
}
```

Expected `pt_get_device_count`:

```json
{
  "status": "success",
  "message": "Device count retrieved from Packet Tracer",
  "connected": true,
  "device_count": 0,
  "data": {
    "device_count": 0
  }
}
```

## Connecting from Claude Code

Use same stdio launch target:

- command: `python`
- args: `["-m", "src.server"]`
- cwd: `D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp`

Example global Claude config shape:

```json
{
  "mcpServers": {
    "cisco-pt-mcp": {
      "type": "stdio",
      "command": "D:\\AA_IA_PROYECTOS\\V2MCP-PACKET-TRACER\\.venv\\Scripts\\python.exe",
      "args": ["-m", "src.server"],
      "cwd": "D:\\AA_IA_PROYECTOS\\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\\cisco-pt-mcp"
    }
  }
}
```

## Install MCPBridge in Packet Tracer

Packet Tracer exports encrypted `.pts` files itself. Only the actual PT module payload lives in `packet_tracer/`. NeoCampus planning/support JS lives in `neocampus_support/` and does not need to be imported into Packet Tracer.

1. Open Packet Tracer.
2. Go to `Extensions > Scripting > New PT Script Module`.
3. Name module `MCPBridge`.
4. Add `bridge_controller.js` in Script Engine.
5. Import `bridge_ui.html`, `bridge_ui.css`, `bridge_ui.js` in Custom Interfaces.
6. Save and export module as `MCPBridge.pts`.
7. Install from `Extensions > Scripting > Configure PT Script Modules`.
8. Start module.
9. Open `Extensions > MCP Bridge`.

Required PT privileges:

- menu access
- web views
- `ipc.network()`
- logical workspace access
- localhost HTTP access to `127.0.0.1:37000`

## Phase 2 tools

Active now:

- `pt_check_connection`
- `pt_get_capabilities`
- `pt_get_device_count`
- `pt_generate_vlan_config`
- `pt_generate_router_on_a_stick`
- `pt_generate_dhcp_pools`
- `pt_generate_acl_config`
- `pt_create_topology_from_template`
- `pt_build_neocampus_university`
- `pt_get_topology`
- `pt_clear_workspace`
- `pt_add_device`
- `pt_connect_devices`
- `pt_configure_pc_ip`
- `pt_ping`
- `pt_send_cli_commands`
- `pt_validate`
- `pt_export_topology`
- `create_neocampus_full_topology`
- `configure_all_server_services`
- `configure_dhcp_service`
- `configure_dns_service`
- `configure_mail_service`
- `configure_web_service`
- `configure_ftp_service`
- `configure_iot_service`
- `configure_wireless`
- `create_iot_devices`
- `register_iot_devices`
- `create_canvas_rectangles`
- `create_canvas_notes`
- `validate_neocampus_topology`
- `export_neocampus_status_report`

Available MCP resources:

- `pt://capabilities`
- `pt://wildcards`
- `pt://vlans`
- `pt://dhcp-pools`
- `pt://acl-templates`
- `pt://wireless`
- `pt://iot`
- `pt://advanced-topology-templates`

## Tool behavior

### `pt_check_connection`

Returns bridge status plus source and server URL.

### `pt_get_capabilities`

Returns current advanced-generation and runtime capability flags, including wireless and IoT limitations.

### `pt_get_device_count`

Executes:

```javascript
ipc.network().getDeviceCount()
```

### `pt_get_topology`

Returns:

- device count
- extracted usable link count
- raw Packet Tracer link count
- devices with model, type, coordinates, ports
- links with endpoint names and ports

### `pt_generate_vlan_config`

Generates reusable switch commands for:

- VLAN IDs and names
- access ports
- trunk ports
- allowed VLANs
- native VLAN
- management SVI
- default gateway

### `pt_generate_router_on_a_stick`

Generates reusable commands for:

- parent interface enablement
- subinterfaces
- `encapsulation dot1Q`
- optional native VLAN
- per-subinterface IP addresses

### `pt_generate_dhcp_pools`

Generates reusable commands for:

- `ip dhcp excluded-address`
- `ip dhcp pool`
- `network`
- `default-router`
- `dns-server`
- optional `domain-name`

### `pt_generate_acl_config`

Generates reusable standard or extended ACL commands, including:

- wildcard mask use
- standard ACL rules
- extended ACL rules
- interface/subinterface application
- inbound/outbound direction

### `pt_create_topology_from_template`

Current advanced reusable template:

- `campus_vlan_dhcp_acl_iot`

This currently generates:

- device/link plan
- VLAN model
- router-on-a-stick config
- DHCP pool config
- ACL config
- validation command plan
- wireless and IoT capability warnings

Runtime execution of this advanced template is not fully supported yet.

### `pt_build_neocampus_university`

Builds reusable NeoCampus University package for:

- hierarchical device/layout plan
- VLAN/IP/DHCP/ACL/NAT config bundles
- server, wireless, and IoT documentation bundle
- ordered runtime steps for supported Packet Tracer automation

If `execute: true`, current V3 bridge will automate supported steps only:

- place supported routers, switches, servers, and PCs
- cable supported links
- apply router/switch CLI baseline
- assign static IPs to servers
- switch PCs to DHCP mode

Still manual after execution:

- DHCP/DNS/MAIL/WEB/FTP service-tab setup on servers
- AP setup
- wireless client join
- IoT device placement/registration

### `pt_clear_workspace`

Removes all devices from logical workspace. Use with care.

### `pt_add_device`

Validated inputs:

- `device_model`
- `device_name`
- `x`
- `y`
- optional `physical_modules`
- optional `module_requirements`
- optional `available_module_ids`

`module_requirements` supports generic selection instead of hardcoding one module id.

Example:

```json
{
  "device_model": "PC-PT",
  "device_name": "PC-WIFI-1",
  "x": 300,
  "y": 220,
  "module_requirements": [
    {
      "required_tags": ["wireless", "802.11ac"],
      "slot_index": 0
    }
  ]
}
```

### `pt_prepare_device_modules`

Now accepts either:

- explicit `physical_modules`
- generic `module_requirements`

### `pt_plan_device_modules`

Dry-run module selection for validated models.

Returns:

- resolved `module_plan`
- `selected_module_ids`
- `primary_port`
- `effective_ports`

### `pt_add_candidate_device`

Use for IoT endpoints, phones, doors, sensors, A/C units, and other PT models not yet in validated catalog.

Required:

- `device_name`
- `x`
- `y`
- `candidate_models`
- `candidate_type_codes`

### `pt_connect_candidate_devices`

Use when at least one side is candidate-only and you already know explicit port names.

### `pt_connect_devices`

Validated inputs:

- left device name
- left model
- left port
- right device name
- right model
- right port
- cable type

### `pt_configure_pc_ip`

Validated host config:

- device name
- model
- `dhcp: true` for DHCP
- or static `ip_address` + `subnet_mask`
- optional gateway
- optional DNS

Example DHCP:

```json
{
  "device_name": "PC1",
  "device_model": "PC-PT",
  "dhcp": true
}
```

Example static:

```json
{
  "device_name": "PC1",
  "device_model": "PC-PT",
  "ip_address": "192.168.10.10",
  "subnet_mask": "255.255.255.0",
  "default_gateway": "192.168.10.1",
  "dns_server": "8.8.8.8"
}
```

### `pt_configure_iot_server`

Can:

- create `Server-PT` if missing
- configure DHCP or static IPv4
- enable IoT service
- attempt IoT account creation

### `pt_configure_iot_device`

Can:

- configure DHCP or static IPv4 on endpoint interface
- configure wireless SSID/password if PT exposes `WirelessClient`
- attempt remote IoT registration if PT exposes `IoeClient`

### `pt_ping`

Validated ping fields:

- source device
- optional source port
- destination device or destination IP
- optional destination port
- optional count
- optional timeout
- optional wait

Example:

```json
{
  "source_device": "PC1",
  "destination_device": "R1",
  "destination_ip": "192.168.10.1",
  "count": 4
}
```

### `pt_send_cli_commands`

Modes:

- `exec`
- `config`

Server-side normalization:

- exec: `end`, `enable`, then commands
- config: `end`, `enable`, `configure terminal`, commands, `end`, `write memory`

### `pt_validate`

Current checks:

- bridge connection
- duplicate device names
- topology snapshot consistency

### `pt_export_topology`

Returns same structured topology payload as `pt_get_topology`.

## Catalogs

Current validated catalogs:

- `catalogs/devices.json`
- `catalogs/ports.json`
- `catalogs/cables.json`
- `catalogs/modules.json`

Current minimum supported models:

- routers: `1941`, `2901`, `2911`
- switches: `2960-24TT`, `3560`
- end devices: `PC-PT`, `Laptop-PT`, `Server-PT`

Current minimum supported cable types:

- `copper_straight_through`
- `copper_crossover`
- `serial_dce`
- `fiber`
- `console`

## Testing now

Recommended order:

1. `pt_check_connection`
2. `pt_get_device_count`
3. `pt_get_topology`
4. `pt_add_device`
5. `pt_connect_devices`
6. `pt_configure_pc_ip`
7. `pt_send_cli_commands`
8. `pt_validate`
9. `pt_export_topology`

Do not jump to template topology generation yet.

## Known limitations

- No `run_any_javascript` tool by design.
- No template-based topology creator yet.
- CLI output capture depends on Packet Tracer device IPC behavior and may need one more hardening pass.
- `pt_validate` is still basic; deeper cable compatibility rules come next.
- Pure unit tests not added yet.
- This workspace originally lacked Python runtime, so local automated verification from this agent session is still partial.

## Troubleshooting

If Codex cannot see tools:

1. Confirm `python -m src.server` starts without error.
2. Confirm Codex config `cwd` points to project root.
3. Confirm Packet Tracer bridge is connected.

If tool waits forever:

1. Confirm MCP Bridge UI shows `Connected`.
2. Confirm PT module is running.
3. Confirm `bridge_ui.js` is updated to consume `operation_id` and `operation_type`.
4. Check bridge log for `CMD`, `OK`, `ERROR`.

If PT operation fails:

1. Verify model name exists in `catalogs/devices.json`.
2. Verify port name exists in `catalogs/ports.json`.
3. Verify cable type exists in `catalogs/cables.json`.
