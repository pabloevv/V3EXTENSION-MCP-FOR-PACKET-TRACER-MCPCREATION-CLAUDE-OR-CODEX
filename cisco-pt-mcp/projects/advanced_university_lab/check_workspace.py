"""Check workspace methods and try IoT device creation with various type codes."""
import json
import sys
import urllib.error
import urllib.request

BRIDGE_URL = "http://127.0.0.1:37000"


def queue_operation(operation: str, payload: dict, timeout: int = 60) -> dict:
    data = json.dumps({"operation": operation, "payload": payload, "timeout": timeout}).encode()
    req = urllib.request.Request(
        f"{BRIDGE_URL}/queue/enqueue",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 10) as r:
            resp = json.loads(r.read())
    except urllib.error.HTTPError as exc:
        body = exc.read().decode()
        raise RuntimeError(f"{operation} HTTP {exc.code}: {body}") from exc
    return resp.get("result", resp)


if __name__ == "__main__":
    print("=== WORKSPACE METHODS ===")
    caps = queue_operation("discover_runtime_capabilities", {})
    methods = caps.get("workspace", [])
    print(f"  {len(methods)} methods: " + ", ".join(methods))

    # Try probe_device_creation if available (requires bridge reload)
    print()
    print("=== TESTING probe_device_creation ===")
    try:
        probe = queue_operation("probe_device_creation", {
            "models": ["Smart Fan", "Fan", "SmartFan"],
            "type_codes": [27, 28, 36, 37, 38, 39, 40, 41, 42],
            "x": 100, "y": 100,
        }, timeout=60)
        print("probe_device_creation supported!")
        combos = probe.get("successful_combinations", [])
        if combos:
            print(f"  Successful: {combos}")
        else:
            print("  No successful combinations found.")
    except RuntimeError as e:
        print(f"  probe_device_creation not yet loaded: {e}")
        print("  --> Restart PT or reload the bridge extension, then run probe_iot_devices.py")
