import argparse
import json
import math
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

DEFAULT_PROFILE = Path(__file__).parent / "profiles" / "industrial_sensors.yaml"


def load_profile(path: Path = DEFAULT_PROFILE) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_tick_payloads(
    profile: dict[str, Any],
    workspace_slug: str,
    step: int,
    spike: tuple[str, str, float] | None = None,
    drop_heartbeat_devices: set[str] | None = None,
) -> list[dict[str, Any]]:
    now_iso = datetime.now(UTC).isoformat()
    dropped = drop_heartbeat_devices or set()
    messages: list[dict[str, Any]] = []

    for dev in profile.get("devices", []):
        code = dev["device_code"]
        metric = dev["metric"]
        unit = dev["unit"]
        val = round(
            float(dev["base"]) + float(dev["amplitude"]) * math.sin(2 * math.pi * (step % 48) / 48.0),
            2,
        )
        if spike and spike[0] == code and spike[1] == metric:
            val = float(spike[2])

        messages.append(
            {
                "channel": "telemetry",
                "topic": f"zoriva/{workspace_slug}/devices/{code}/telemetry",
                "device_code": code,
                "payload": {
                    "timestamp": now_iso,
                    "metrics": {metric: val},
                    "units": {metric: unit},
                    "metadata": {"simulator_step": step},
                },
            }
        )
        if code not in dropped:
            messages.append(
                {
                    "channel": "heartbeat",
                    "topic": f"zoriva/{workspace_slug}/devices/{code}/heartbeat",
                    "device_code": code,
                    "payload": {"timestamp": now_iso, "status": "alive"},
                }
            )
    return messages


def main() -> None:
    parser = argparse.ArgumentParser(description="ZORIVA IoT Telemetry Simulator")
    parser.add_argument("--mode", choices=["dry-run", "rest", "mqtt"], default="dry-run")
    parser.add_argument("--workspace", default="demo-plant-a")
    parser.add_argument("--iterations", type=int, default=1)
    parser.add_argument("--interval", type=float, default=5.0)
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--token", default="")
    parser.add_argument("--workspace-id", default="")
    parser.add_argument("--mqtt-host", default="localhost")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--inject-spike", nargs=3, metavar=("DEVICE", "METRIC", "VALUE"))
    parser.add_argument("--drop-heartbeat", action="append", default=[])
    args = parser.parse_args()

    profile = load_profile()
    spike = (
        (args.inject_spike[0], args.inject_spike[1], float(args.inject_spike[2]))
        if args.inject_spike
        else None
    )
    dropped = set(args.drop_heartbeat)

    for step in range(args.iterations):
        msgs = build_tick_payloads(profile, args.workspace, step, spike=spike, drop_heartbeat_devices=dropped)
        if args.mode == "dry-run":
            for m in msgs:
                print(json.dumps(m))
        elif args.mode == "rest":
            items = [
                {
                    "device_code": m["device_code"],
                    "timestamp": m["payload"]["timestamp"],
                    "metrics": m["payload"]["metrics"],
                    "units": m["payload"]["units"],
                    "metadata": m["payload"]["metadata"],
                }
                for m in msgs
                if m["channel"] == "telemetry"
            ]
            req = urllib.request.Request(
                f"{args.api_url.rstrip('/')}/api/v1/telemetry/ingest",
                data=json.dumps({"source": "simulator", "items": items}).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {args.token}",
                    "X-Workspace-Id": args.workspace_id,
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                print(resp.read().decode("utf-8"))
        elif args.mode == "mqtt":
            import paho.mqtt.publish as publish  # type: ignore[import-untyped]

            mqtt_msgs = [(m["topic"], json.dumps(m["payload"])) for m in msgs]
            publish.multiple(mqtt_msgs, hostname=args.mqtt_host, port=args.mqtt_port)
            print(json.dumps({"published": len(mqtt_msgs), "step": step}))

        if step + 1 < args.iterations:
            time.sleep(args.interval)


if __name__ == "__main__":
    main()
