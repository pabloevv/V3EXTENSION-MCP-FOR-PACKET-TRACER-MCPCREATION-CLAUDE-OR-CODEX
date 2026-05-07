# MCPBridge PT Script Module Source

Packet Tracer PT Script Modules are encrypted `.pts` artifacts created and exported by Packet Tracer itself.

The PT module payload is intentionally limited to these files:

- `packet_tracer/bridge_controller.js`
- `packet_tracer/bridge_ui.html`
- `packet_tracer/bridge_ui.css`
- `packet_tracer/bridge_ui.js`

The NeoCampus helper/planning JavaScript files were moved to `neocampus_support/` and are repository-side support assets only. They do not need to be imported into Packet Tracer.

Use the README instructions to add `bridge_controller.js` to Script Engine, add the three UI files to Custom Interfaces, assign the required privileges, export the module as `MCPBridge.pts`, and install it from `Extensions > Scripting > Configure PT Script Modules`.
