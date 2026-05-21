"""Probe PT to find working type_code/model combinations for IoT end devices."""
import json
import sys
import urllib.error
import urllib.request

BRIDGE_URL = "http://127.0.0.1:37000"


def queue_operation(operation: str, payload: dict, timeout: int = 180) -> dict:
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
    print("Probing PT for IoT device creation capabilities...")
    print("Tries every type_code 0-49 against common IoT model names.")
    print("May take up to 3 minutes.")
    print()

    try:
        result = queue_operation("probe_device_creation", {
            "models": [
                "Smart Fan", "SmartFan", "Fan",
                "Smart Light", "SmartLight",
                "Smart Door", "SmartDoor",
                "AC", "Air Conditioner",
                "Camera",
                "Motion Sensor", "MotionSensor",
                "Motion Detector",
                "Sprinkler", "Lawn Sprinkler",
                "Smoke Detector", "Temperature Sensor",
                "Humidifier", "CO Detector",
                "Garage Door", "Siren",
                "Window", "Smart Blinds",
            ],
            "type_codes": list(range(0, 50)),
            "x": 50,
            "y": 50,
        }, timeout=180)

        print("=== WORKSPACE METHODS ===")
        methods = result.get("workspace_methods", [])
        if methods:
            print("  " + ", ".join(methods))
        else:
            print("  (none)")

        print()
        print("=== SUCCESSFUL COMBINATIONS ===")
        combos = result.get("successful_combinations", [])
        if combos:
            for c in combos:
                print(f"  type_code={c['type_code']:3d}  model={c['model']!r:30s}  actual={c['actual_model']!r}  actual_type={c.get('actual_type')}")
        else:
            print("  NONE")
            print()
            print("No IoT device could be created via workspace.addDevice().")
            print("IoT/End devices must be placed manually from the PT End Devices palette.")

        with open("probe_iot_result.json", "w") as f:
            json.dump(result, f, indent=2)
        print()
        print("Full result -> probe_iot_result.json")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
