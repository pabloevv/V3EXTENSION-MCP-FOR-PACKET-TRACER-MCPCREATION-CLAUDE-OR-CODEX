# cisco-pt-mcp Context

This file is the high-signal project memory for `cisco-pt-mcp`.

It explains:

- what the project is
- how the current implementation works
- which files matter
- what is already working
- what is still broken
- how to extend it safely

It is meant for future work by Codex, Claude Code, or a human maintainer.

## 1. Goal

`cisco-pt-mcp` is a real bridge between an LLM coding agent and Cisco Packet Tracer.

Target architecture:

`Codex / Claude Code -> MCP stdio -> Python server -> HTTP localhost -> PT Script Module -> Packet Tracer ipc`

The purpose is to let the LLM create, inspect, and validate real Packet Tracer topologies through safe, validated tools.

This project does **not** allow arbitrary JavaScript execution from the LLM.

Everything must go through validated tools.

## 2. High-level architecture

There are two main runtime components:

1. Python MCP server
2. Packet Tracer PT Script Module

### 2.1 Python MCP server

Responsibilities:

- expose MCP tools over `stdio`
- validate tool input
- serialize operations
- maintain bridge state
- host local HTTP bridge on `127.0.0.1:37000`
- queue operations for Packet Tracer
- wait for results and return structured JSON

### 2.2 Packet Tracer PT Script Module

Responsibilities:

- show `Extensions > MCP Bridge`
- open UI window
- connect/disconnect to local bridge
- poll `/queue/next`
- execute one operation at a time inside Packet Tracer
- post results back to `/queue/result`
- log bridge activity visibly in UI

## 3. Important folders and files

## 3.1 Python server side

- [server/main.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\main.py)
  Main bootstrap for MCP + HTTP server.

- [server/mcp_stdio.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\mcp_stdio.py)
  MCP stdio transport implementation.

- [server/http_bridge.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\http_bridge.py)
  Local HTTP endpoints used by the PT bridge.

- [server/bridge_state.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\bridge_state.py)
  In-memory queue, bridge connection state, logs, operation result waiting.

- [server/toolkit.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\toolkit.py)
  MCP tool definitions and handlers.

- [server/advanced.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\advanced.py)
  Reusable advanced-generation layer for VLANs, trunks, router-on-a-stick, DHCP, ACLs, wireless plans, IoT plans, wildcard conversion, and advanced topology templates.

- [server/resources.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\resources.py)
  MCP resource registry for `pt://...` resources.

- [server/validation.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\validation.py)
  Catalog validation, IPv4 validation, subnet validation, device-name checks.

- [server/catalog.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\catalog.py)
  Loads JSON catalogs.

- [server/results.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\results.py)
  Structured success/error response helpers.

## 3.2 Packet Tracer side

- [packet_tracer/bridge_controller.js](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\packet_tracer\bridge_controller.js)
  Main PT Script Engine adapter.

- [packet_tracer/bridge_ui.html](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\packet_tracer\bridge_ui.html)
  Bridge UI markup.

- [packet_tracer/bridge_ui.css](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\packet_tracer\bridge_ui.css)
  Bridge UI styling.

- [packet_tracer/bridge_ui.js](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\packet_tracer\bridge_ui.js)
  Bridge UI behavior, polling loop, result callback, log formatting.

- [MCPBridge.pts.source.md](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\MCPBridge.pts.source.md)
  Source notes for PT module packaging.

- [neocampus_support/README.md](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\neocampus_support\README.md)
  Clarifies that the NeoCampus helper JS files are repo-side support assets and not PT module payload files.

## 3.3 Catalogs

- [catalogs/devices.json](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\catalogs\devices.json)
- [catalogs/ports.json](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\catalogs\ports.json)
- [catalogs/cables.json](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\catalogs\cables.json)
- [catalogs/templates.json](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\catalogs\templates.json)

These define the validated universe for models, ports, and cable types.

## 4. Local HTTP API

Current bridge endpoints:

- `GET /`
- `GET /health`
- `GET /bridge/status`
- `POST /bridge/connect`
- `POST /bridge/disconnect`
- `POST /bridge/clear-log`
- `GET /queue/next`
- `POST /queue/result`
- `POST /log`
- `POST /queue/enqueue`

### 4.1 `/queue/enqueue`

This endpoint is mainly for local debug and direct testing.

Normal flow in production is:

- MCP tool handler calls `bridge_state.enqueue_operation(...)`
- PT UI polls `/queue/next`
- PT executes and posts `/queue/result`

But `/queue/enqueue` is useful to debug PT behavior without going through full MCP client flow.

## 5. Queue model

Every PT operation is serialized.

Important rule:

- never run parallel mutations against Packet Tracer

Flow:

1. Tool validates input.
2. Tool enqueues one operation.
3. PT UI polls `/queue/next`.
4. PT Script Engine executes operation.
5. PT UI receives result callback.
6. PT UI posts `/queue/result`.
7. Python server wakes waiting tool.
8. MCP response returned.

## 6. PT UI and Script Engine flow

### 6.1 UI side

`bridge_ui.js` does this:

- shows status
- polls bridge status
- polls queue only when connected
- logs PT activity
- resolves current `webViewId`
- calls Script Engine with `$se(...)`

### 6.2 Script Engine side

`bridge_controller.js` does this:

- creates menu item `Extensions > MCP Bridge`
- creates web view
- handles operations inside Packet Tracer
- pushes result back into the web view using:

`webView.evaluateJavaScriptAsync("window.__mcpBridgeOnResult(...)")`

This callback path replaced an older `$wvca(...)` flow that was unreliable for this bridge.

### 6.3 Why callback bypass matters

Earlier versions tried to use PT callback bridging directly.

That caused silent failures.

Current design:

- UI queues operation
- Script Engine executes
- Script Engine injects JS result into active web view
- UI posts result back to server

This is the core bridge path that made the MVP reliable.

## 7. Current MCP tools

Current implemented tools in [server/toolkit.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\toolkit.py):

- `pt_check_connection`
- `pt_get_capabilities`
- `pt_generate_vlan_config`
- `pt_generate_router_on_a_stick`
- `pt_generate_dhcp_pools`
- `pt_generate_acl_config`
- `pt_create_topology_from_template`
- `pt_build_neocampus_university`
- `pt_get_device_count`
- `pt_get_topology`
- `pt_clear_workspace`
- `pt_add_device`
- `pt_connect_devices`
- `pt_prepare_device_modules`
- `pt_configure_pc_ip`
- `pt_send_cli_commands`
- `pt_ping`
- `pt_validate`
- `pt_export_topology`

Current MCP resources:

- `pt://capabilities`
- `pt://wildcards`
- `pt://vlans`
- `pt://dhcp-pools`
- `pt://acl-templates`
- `pt://wireless`
- `pt://iot`
- `pt://advanced-topology-templates`

## 8. What each tool does

### 8.1 `pt_check_connection`

Returns whether PT bridge is connected and from which source.

### 8.2 `pt_get_device_count`

Runs:

`ipc.network().getDeviceCount()`

Important:

Packet Tracer includes hidden infrastructure devices in the raw count.

### 8.3 `pt_get_topology`

Returns:

- `device_count`
- `visible_device_count`
- `link_count`
- `raw_link_count`
- `devices`
- `links`
- `hidden_devices`

This tool exists because raw PT counts can be misleading.

### 8.4 Advanced generation tools

These are pure reusable generators and planners. They do not pretend to prove runtime success where the bridge is not yet verified.

- `pt_get_capabilities`
  Returns capability flags and current known limits.

- `pt_generate_vlan_config`
  Generates switch VLAN, access port, trunk port, native VLAN, and management config.

- `pt_generate_router_on_a_stick`
  Generates parent-interface and subinterface config for inter-VLAN routing.

- `pt_generate_dhcp_pools`
  Generates DHCP excluded-address and pool config.

- `pt_generate_acl_config`
  Generates standard or extended ACL config using wildcard masks.

- `pt_create_topology_from_template`
  Generates advanced reusable topology plans. Current advanced template:
  `campus_vlan_dhcp_acl_iot`

- `pt_build_neocampus_university`
  Generates V3-specific NeoCampus package plus ordered runtime operations for supported automation scope. It can also execute supported steps directly through existing safe tools.

### 8.4 `pt_add_device`

Adds a validated model at a position.

Now also:

- rejects duplicate names
- accepts optional `physical_modules`

### 8.5 `pt_connect_devices`

Creates validated cable connection and may auto-activate ports.

It currently:

- validates names
- validates ports
- validates cable type
- creates cable
- can auto-send `no shutdown` on CLI-capable interfaces

### 8.6 `pt_prepare_device_modules`

Installs or replaces physical modules by slot index.

### 8.7 `pt_configure_pc_ip`

Configures end-host addressing.

Supports:

- static IP
- DHCP mode

### 8.8 `pt_send_cli_commands`

Sends normalized command sequences to routers and switches.

It wraps:

- `end`
- `enable`
- optional `configure terminal`
- target commands
- optional `write memory`

### 8.9 `pt_ping`

Intent:

- ping from a source device toward a destination device or destination IP

Tool shape now supports:

- `source_device`
- `source_port`
- `destination_device`
- `destination_port`
- `destination_ip`
- `count`
- `timeout_ms`
- `wait_ms`

Current live runtime status:

- still broken

See section 14.

### 8.10 `pt_validate`

Runs basic checks:

- bridge connected
- duplicate device names
- topology retrieval
- raw vs extracted link-count mismatch warning

### 8.11 `pt_export_topology`

Returns same topology payload as `pt_get_topology`.

## 9. Validation rules

Validation is defensive by design.

Current rules include:

- reject unknown device models
- reject unknown ports for model
- reject unknown cable type
- reject duplicate device names
- reject invalid IPv4
- reject invalid subnet mask
- reject unsupported CLI mode
- reject invalid module plans

This is important because Packet Tracer scripting is permissive but fragile.

The LLM should not guess device models, ports, or cables.

## 10. Topology extraction logic

This was a major pain point.

Earlier bug:

- `link_count` said a link existed
- `links[]` came back empty

Current fix:

`collectTopology()` now extracts links using two paths:

1. `network.getLinkAt(i)` path
2. per-port fallback using `port.getLink()` and remote-port resolution

Returned fields:

- `link_count`: extracted usable links
- `raw_link_count`: raw PT link count

This keeps user-facing topology honest while still preserving PT internals.

## 11. Current PT bridge UI behavior

UI shows:

- connected/disconnected state
- local server URL
- connect/disconnect buttons
- clear log button
- refresh status button
- pretty/compact log toggle
- visible command log

Current key log entries include:

- `PT UI booted`
- `Bridge connected`
- `Bridge disconnected`
- `PT UI received queued operation`
- `PT UI resolved webViewId`
- `PT UI received script engine callback`
- `Completed <operation>`
- `Failed <operation>`

These logs are essential for debugging queue issues.

## 12. Current known working features

These have been exercised live against Packet Tracer:

- PT bridge menu appears
- bridge window opens
- UI connects to Python server
- `/health` works
- `pt_check_connection` works
- `pt_get_device_count` works
- `pt_get_topology` works
- `pt_add_device` works
- `pt_connect_devices` works
- `pt_configure_pc_ip` static mode works
- `pt_send_cli_commands` works
- `pt_clear_workspace` works

Also proven:

- real topologies can be created from zero
- routers, switches, and PCs can be placed and linked
- router interfaces can be configured and saved
- raw/extracted link counts now align on tested topologies

## 13. Recent live topology examples

### 13.1 Small direct lab

Built:

- `R1`
- `PC1`
- direct cable
- static host config
- router interface config

### 13.2 Medium switched lab

Built:

- `R1`
- `S1`
- `PC1`
- `PC2`

All linked correctly and exported correctly.

### 13.3 `/29` constrained lab

Built from zero:

- `R1`
- `S1`
- `PC1`
- `PC2`
- `PC3`
- `PC4`
- `PC5`

Addressing:

- network `10.0.0.0/29`
- mask `255.255.255.248`
- router `10.0.0.1`
- PCs `10.0.0.2` through `10.0.0.6`

Reason:

- `/29` has 6 usable host IPs
- enough for one router plus five PCs
- not enough left for switch management IP

This lab proved:

- small-subnet planning works
- topology creation from zero works
- static addressing with non-`192.x.x.x` space works

## 14. Current known broken area: `pt_ping`

This is the main unresolved runtime bug.

History:

### 14.1 Old bug

Old ping logic used PT ICMP process directly.

That failed with:

- `invalid string position`

### 14.2 Second attempt

Second attempt moved to event-driven ping process.

That still did not complete reliably.

### 14.3 Current attempt

Current code uses terminal-based ping:

- hosts/laptops/servers: `getCommandPrompt()`
- CLI devices: `getCommandLine()`
- register `outputWritten`
- register `commandEnded`
- run `ping <destination_ip>`
- collect output

Current live status:

- topology ops still work
- ping requests still time out
- PT UI shows queued ping and resolved web view
- but no result callback arrives

So dead zone is still inside PT Script Engine ping execution path.

Most likely next work:

- add deep PT-side ping trace logs around:
  - terminal discovery
  - event registration
  - `enterCommand(...)`
  - `outputWritten`
  - `commandEnded`
- confirm whether PT terminal events fire at all from Script Modules
- if not, use a different PT command execution path

## 15. Physical modules support

Support has started.

`pt_add_device` and `pt_prepare_device_modules` can pass a slot plan like:

```json
{
  "device_model": "2911",
  "device_name": "R1",
  "x": 300,
  "y": 100,
  "physical_modules": [
    {
      "module_id": "HWIC-2T",
      "slot_index": 0
    }
  ]
}
```

PT side uses:

- `device.getRootModule()`
- `removeModuleAt(slotIndex)`
- `addModuleAt(moduleId, slotIndex)`
- `device.skipBoot()`

This area still needs broader model testing.

## 16. Why source-to-destination testing matters

Future validation must think in network terms, not just raw IPs.

Connectivity tests should eventually support:

- source device
- source interface
- destination device
- destination interface
- destination IP if explicit
- protocol
- expected policy outcome

This will matter for:

- VLAN validation
- DHCP pool path testing
- ACL wildcard testing
- WiFi SSID and security validation
- IoT reachability
- inter-VLAN routing
- static routes and dynamic routing

That is why `pt_ping` tool shape was expanded to include source and destination device semantics.

## 17. Recommended near-term roadmap

Do not jump to full template automation until ping/validation path is stable.

Recommended order:

1. Fix `pt_ping` live runtime behavior.
2. Add richer PT-side ping logs.
3. Add source/destination device aware connectivity results.
4. Add switch management IP workflow for `/28` or larger labs.
5. Add wireless router configuration adapter.
6. Add laptop WiFi configuration adapter.
7. Add topology templates.
8. Add pre/post validation for each template.

## 18. Safe extension rules

When modifying this project:

- do not expose arbitrary JavaScript execution
- keep one-operation-at-a-time execution
- validate device model, port, and cable type first
- prefer explicit failures over guessing
- keep PT UI logs verbose enough for debugging
- do not trust raw PT counts alone
- preserve structured JSON outputs

## 19. How to reload PT module after JS changes

When `bridge_controller.js` or `bridge_ui.js` changes:

1. Re-copy changed file into PT Script Module.
2. Click `Stop`.
3. Click `Start`.
4. Open bridge window.
5. Close bridge window.
6. Open bridge window again.
7. Click `Disconnect`.
8. Click `Connect`.

This matters because PT can keep stale web view state if not reloaded cleanly.

## 20. Bottom line

Current project state is beyond MVP.

It already proves:

- real topology creation works
- safe validated mutations work
- CLI configuration works
- topology export works
- localhost bridge works
- Codex/Claude-oriented architecture is viable

Main blocker left before more advanced validation:

- reliable live `pt_ping`

Once `pt_ping` is stable, the path to:

- VLAN tests
- DHCP tests
- ACL tests
- WiFi tests
- IoT tests

becomes much cleaner and much safer.

## 21. Simple feature demo flow

There is now a second reusable demo path in addition to NeoCampus:

- [server/simple_feature_demo.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\simple_feature_demo.py)
  Builds the compact `simple_feature_demo` profile plus its executable runtime package.

Related MCP tools in [server/toolkit.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\toolkit.py):

- `pt_build_simple_feature_demo`
- `create_simple_feature_demo_topology`

Execution model:

1. Build base wired topology from `_BASE_RUNTIME_DEVICES`.
2. Push router/switch CLI baseline.
3. Configure static server IPs and DHCP mode on demo PCs.
4. Attempt service, wireless, IoT, rectangle, and note automation through PT-side runtime ops.

Important:

- simple demo is intentionally smaller than NeoCampus
- it is the best current practice/lab target when fast iteration matters
- remaining blockers are still mostly PT runtime/API limits, not topology generation

## 22. Canvas placement rules

Simple-demo canvas geometry is no longer hand-placed with fragile fixed note coordinates.

Source of truth:

- `_CANVAS_AREA_SPECS` in [server/simple_feature_demo.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\simple_feature_demo.py)

Current behavior:

- each area declares `device_names`, `padding`, `min_size`, `layer`, and `color`
- Python computes `start_x`, `start_y`, `end_x`, `end_y`
- notes are placed from computed area bounds, not guessed manually
- note Y is intentionally above the first device band so note text stays visible
- note layer is explicitly higher than area layer using `note_layer`

PT-side normalization in [packet_tracer/bridge_controller.js](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\packet_tracer\bridge_controller.js):

- `normalizeCanvasArea(...)`
- `getCanvasNoteX(...)`
- `getCanvasNoteY(...)`
- `getCanvasNoteLayer(...)`

This matters because older note logic used:

- fixed `note_x`
- fixed `note_y`
- `layer + 0.1`

That was too weak for reliable visibility and too brittle for future profile changes.

## 23. Tests for simple demo placement

New coverage:

- [tests/test_simple_feature_demo.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\tests\test_simple_feature_demo.py)

What it verifies:

- each computed canvas area encloses its mapped devices
- each note is above its device cluster
- each note layer is above area layer
- wireless and IoT areas preserve minimum room

Last local check run:

- `python -m unittest discover -s tests -p "test_*.py"`
- result: `15 tests OK`

Live PT smoke check status for this session:

- `packet_tracer_v2` readiness call failed with `All connection attempts failed`
- so local tests passed, but real PT canvas verification still requires bridge/PT session online and reloaded

## 24. Generic topology layout engine

New reusable layout engine:

- [server/topology_layout.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\topology_layout.py)

Why it exists:

- avoid hardcoded `x` / `y` placement for every future topology
- avoid hardcoded area naming for every future topology
- let device count drive area sizing and slot placement
- attach stable metadata for later automation and validation

Current behavior:

- areas are declared by `key`, optional `name`, `band`, `order`, color, and sizing hints
- devices are declared by `area_key`, model, count or explicit names, and extra metadata
- missing areas are auto-created
- unnamed areas become `Area NN - <Title>`
- unnamed devices can be generated from `name_prefix` + sequence
- every device gets:
  - `layout_device_id`
  - `creation_index`
  - `area_id`
  - `slot_index`
  - `slot_row`
  - `slot_col`

Placement model:

- each band is laid out left-to-right
- band rows stack top-to-bottom
- area width/height grows from:
  - device count
  - column count
  - slot spacing
  - padding
  - minimum size
- note position stays above device rows

Simple demo now consumes this engine instead of owning fixed coordinate tables directly.

Tests:

- [tests/test_topology_layout.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\tests\test_topology_layout.py)

What it proves:

- automatic area names work
- automatic device names work
- device IDs and slot metadata are assigned
- generated device positions stay inside generated areas

## 25. Generic topology spec builder

There is now a higher-level arbitrary topology builder:

- [server/topology_spec_builder.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\topology_spec_builder.py)

Main goal:

- turn `topology_spec -> runtime_profile + runtime_operations`
- avoid hardcoding one topology at a time

Current abstraction layers:

1. area generation
2. device generation
3. link expansion
4. automatic port assignment
5. role-template config generation
6. wireless/IoT/canvas profile extraction

Supported link spec forms:

- `direct`
- `star`
- `chain`

Automatic port assignment rules:

- uses explicit `left_port` / `right_port` first
- else uses device `port_names` or `primary_port`
- else uses validated port catalog for known models
- preference hints supported:
  - `gigabit`
  - `fastethernet`
  - `ethernet`
  - `uplink`
  - `access`

Current role templates:

- `router`
- `edge_router`
- `switch`
- `l2_switch`
- `l3_switch`
- `multilayer_switch`
- `host`
- `server`
- `pc`
- `laptop`
- `access_point`
- `wireless_client`
- `iot_endpoint`
- `iot_device`

Runtime step kinds now supported in toolkit:

- `add_device`
- `add_candidate_device`
- `connect_devices`
- `connect_candidate_devices`
- `send_cli_commands`
- `configure_pc_ip`

Important split:

- validated models go through catalog validation and normal `add_device`
- candidate-only devices go through `add_candidate_device`
- this is how arbitrary PT-side devices can be attempted without forcing them into current safe catalog

## 26. Candidate-device path

Why this exists:

- catalog still covers only a small validated core
- PT bridge supports more device models than catalog currently validates

PT-side support now includes candidate-device placement via:

- `add_candidate_device` in [packet_tracer/bridge_controller.js](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\packet_tracer\bridge_controller.js)

Usage model:

- provide `candidate_models`
- provide `candidate_type_codes`
- PT bridge tries combinations until one works

This is especially useful for:

- APs
- smartphones
- tablets
- wireless end devices
- Smart Door
- Smart Light
- Smoke Detector
- Temperature Sensor
- Camera
- Motion Sensor
- Sprinkler
- Smart Fan

Important limit:

- automatic port validation for candidate-only devices is not guaranteed
- if the candidate device needs wired links and is not catalog-validated, prefer explicit `port_names`, `primary_port`, or explicit link port fields

## 27. Generic topology tool

Toolkit now exposes:

- `pt_build_topology_from_spec`

Behavior:

- generates package when `execute=false`
- optionally clears workspace
- executes generated runtime steps
- then optionally runs:
  - `configure_server_services`
  - `configure_wireless`
  - `create_iot_devices`
  - `register_iot_devices`
  - `create_canvas_rectangles`
  - `create_canvas_notes`

depending on generated profile contents

## 28. New tests

Added:

- [tests/test_topology_spec_builder.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\tests\test_topology_spec_builder.py)

It verifies:

- star-topology link expansion
- automatic switch-port assignment
- host DHCP op generation
- router/L3-switch template generation
- wireless/IoT profile extraction
- candidate-device runtime op generation

Latest local test run:

- `python -m unittest discover -s tests -p "test_*.py"`
- result: `21 tests OK`

Latest PT readiness probe in this session:

- failed with `All connection attempts failed`
- so live PT verification still blocked by offline bridge/runtime

## 29. Generic physical-module selection

New catalog:

- `catalogs/modules.json`

Purpose:

- stop hardcoding module ids in one-off topology scripts
- select host/device modules from requirements + topology context
- expose resulting ports so link assignment and host IP config can use them

Current curated module metadata includes:

- copper NICs
- fiber NICs
- Wi-Fi modules
- cellular modules
- analog modem
- audio peripherals

Main implementation:

- [server/module_selection.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\module_selection.py)

Current behavior:

- explicit `physical_modules` still works
- new `module_requirements` can select modules by tags instead of fixed module id
- topology builder can infer module need from:
  - `role_template=wireless_client`
  - `wireless_standard`
  - `wan_access`
  - link-side port preferences like `gigabit`, `fast`, `wireless`, `cellular`
  - explicit link port names like `GigabitEthernet0`, `Wireless0`, `Cellular0`

Important outputs after selection:

- `physical_modules`
- `selected_module_ids`
- `primary_port`
- `port_names`
- `module_selection_mode`

Where it is used:

- `pt_build_topology_from_spec`
- `pt_add_device`
- `pt_prepare_device_modules`
- `pt_plan_device_modules`

Tool-level change:

- `pt_plan_device_modules` now exists as dry-run selector
- `pt_add_device` and `pt_prepare_device_modules` accept:
  - `physical_modules`
  - `module_requirements`
  - optional `available_module_ids`

Catalog/validation changes:

- `catalogs/devices.json` now declares curated `supported_modules` for `PC-PT`
- `catalogs/ports.json` now exposes union modular host ports so validated link/config tools can target:
  - `FastEthernet0`
  - `GigabitEthernet0`
  - `Wireless0`
  - `Cellular0`
  - `Modem0`

Current curated PC module list came from Packet Tracer physical-module view shown in session:

- `WMP300N`
- `PT-HOST-NM-1AM`
- `PT-HOST-NM-1CFE`
- `PT-HOST-NM-1CGE`
- `PT-HOST-NM-1FFE`
- `PT-HOST-NM-1FFE-SM`
- `PT-HOST-NM-1FGE`
- `PT-HOST-NM-1FGE-SM`
- `PT-HOST-NM-1W`
- `PT-HOST-NM-1W-A`
- `PT-HOST-NM-1W-AC`
- `PT-HOST-NM-3G/4G`
- `PT-HOST-NM-5G`
- `PT-HEADPHONE`
- `PT-MICROPHONE`

New tests added in [tests/test_topology_spec_builder.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\tests\test_topology_spec_builder.py):

- validated PC wireless-client auto-module selection chooses `PT-HOST-NM-1W-AC`
- gigabit link preference auto-selects `PT-HOST-NM-1CGE`
- audio requirements can select `PT-MICROPHONE` + `PT-HEADPHONE`

Latest local verification after this refactor:

- `python -c "import server.toolkit; print('ok')"` -> OK
- `python -m unittest discover -s tests -p "test_*.py"` -> `24 tests OK`

Latest PT MCP readiness after this refactor:

- `get_real_mode_readiness` failed with `All connection attempts failed`
- so no live Packet Tracer smoke could run in this session

## 30. IoT device + server config path

New public MCP tools in [server/toolkit.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\server\toolkit.py):

- `pt_add_candidate_device`
- `pt_connect_candidate_devices`
- `pt_configure_iot_server`
- `pt_configure_iot_device`

Main purpose:

- create candidate-only PT IoT devices directly
- connect candidate devices with explicit ports
- create/configure IoT-capable servers
- configure IoT endpoint addressing, wireless, and remote registration

Bridge-side support added in [packet_tracer/bridge_controller.js](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\packet_tracer\bridge_controller.js):

- generic `applyEndpointIpConfig(...)`
- `configureIotServerSpec(...)`
- `configureExistingIoTDevice(...)`
- runtime op handling for:
  - `configure_endpoint_ip`
  - `configure_iot_server`
  - `configure_iot_device`

Important behavior:

- `configure_pc_ip` path is now internally generalized to same endpoint-IP helper used for IoT endpoints
- IoT profile registration flow now reuses same generic IoT-device config helper instead of only calling `setupRemoteApi(...)`
- runtime profile extraction for `iot_endpoint` / `iot_device` now preserves:
  - interface name
  - IP mode/static fields
  - SSID/password
  - registration mode/server/ip/user/password

Current limits:

- current API still may not expose enough methods on all PT IoT models
- Home Gateway registration is still best-effort and not verified
- Remote-server registration tries common `IoeClient` method names, but live PT confirmation still requires online bridge/runtime

New tests:

- [tests/test_toolkit_iot.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\tests\test_toolkit_iot.py)
- updated [tests/test_topology_spec_builder.py](D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp\tests\test_topology_spec_builder.py)

Latest local verification after IoT refactor:

- `python -c "import server.toolkit; print('ok')"` -> OK
- `python -m unittest discover -s tests -p "test_*.py"` -> `26 tests OK`
- `node --check packet_tracer/bridge_controller.js` -> OK

Claude hookup done in this session:

- global Claude config file detected at `C:\Users\INTEL\.claude.json`
- top-level `mcpServers.cisco-pt-mcp` added with:
  - command: `D:\AA_IA_PROYECTOS\V2MCP-PACKET-TRACER\.venv\Scripts\python.exe`
  - args: `-m src.server`
  - cwd: `D:\AA_IA_PROYECTOS\V3EXTENSION-MCP-FOR-PACKET-TRACER+MCPCREATION-CLAUDE-OR-CODEX\cisco-pt-mcp`

Claude CLI note:

- `claude` command was not available in PATH in this session
- so integration was done by editing Claude global config directly instead of using CLI helper commands
