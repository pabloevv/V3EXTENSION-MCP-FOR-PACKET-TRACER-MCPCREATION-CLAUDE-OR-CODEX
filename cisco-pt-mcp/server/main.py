from __future__ import annotations

import argparse
import threading
from pathlib import Path

from .bridge_state import BridgeState
from .advanced import build_advanced_resources
from .catalog import load_catalogs
from .http_bridge import create_http_server
from .mcp_stdio import MCPStdioServer
from .resources import ResourceRegistry
from .toolkit import PacketTracerTools


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Cisco Packet Tracer MCP bridge server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=37000, type=int)
    parser.add_argument("--http-only", action="store_true", help="Run only the localhost HTTP bridge")
    return parser


def main() -> None:
    parser = build_argument_parser()
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent.parent
    bridge_state = BridgeState(server_url=f"http://{args.host}:{args.port}")
    catalogs = load_catalogs(base_dir)
    tools = PacketTracerTools(bridge_state=bridge_state, catalogs=catalogs)
    resources = ResourceRegistry(build_advanced_resources(catalogs))

    try:
        http_server = create_http_server(args.host, args.port, bridge_state)
    except OSError as exc:
        import sys as _sys
        print(f"WARNING: HTTP bridge could not bind {args.host}:{args.port} — {exc}", file=_sys.stderr)
        if args.http_only:
            raise
        MCPStdioServer(tools, resources=resources).serve_forever()
        return
    http_thread = threading.Thread(target=http_server.serve_forever, daemon=True, name="http-bridge")
    http_thread.start()
    bridge_state.append_log("OK", "HTTP bridge server started", {"server_url": bridge_state.server_url})

    if args.http_only:
        http_thread.join()
        return

    MCPStdioServer(tools, resources=resources).serve_forever()


if __name__ == "__main__":
    main()
