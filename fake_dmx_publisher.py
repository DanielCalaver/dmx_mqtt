"""Fake DMX publisher - fabricates DMX frames and publishes to MQTT.

Use this to validate the MQTT side of the pipeline (broker, subscribers,
downstream consumers) when no physical DMX source is available.

Publishes in the exact same shape as dmx_mqtt_bridge.py:
  - dmx/{universe}        JSON: {"timestamp": ms, "channels": [...]}
  - dmx/{universe}/{idx}  string value
"""

import argparse
import json
import math
import time
from paho.mqtt import client as mqtt_client


def build_frame(tick: int, pattern: str) -> list[int]:
    """Generate 512 channel values for the given tick."""
    if pattern == "sweep":
        head = tick % 512
        return [255 if i == head else 0 for i in range(512)]
    if pattern == "sine":
        return [int(127 + 127 * math.sin((tick + i) * 0.05)) for i in range(512)]
    if pattern == "ramp":
        return [(tick + i) % 256 for i in range(512)]
    if pattern == "static":
        return [i % 256 for i in range(512)]
    raise ValueError(f"Unknown pattern: {pattern}")


def main():
    parser = argparse.ArgumentParser(description="Fake DMX -> MQTT publisher (no hardware)")
    parser.add_argument("--mqtt-broker", default="localhost")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--topic-root", default="dmx")
    parser.add_argument("--universe", type=int, default=1)
    parser.add_argument("--rate", type=float, default=10.0, help="Frames per second")
    parser.add_argument("--pattern", choices=["sweep", "sine", "ramp", "static"], default="sweep")
    parser.add_argument("--per-channel", action="store_true",
                        help="Also publish individual dmx/U/N topics (heavy: 512 msgs/frame)")
    args = parser.parse_args()

    client = mqtt_client.Client(
        callback_api_version=mqtt_client.CallbackAPIVersion.VERSION1,
        client_id="fake-dmx-pub",
    )
    client.connect(args.mqtt_broker, args.mqtt_port)
    client.loop_start()
    print(f"Connected to {args.mqtt_broker}:{args.mqtt_port}, publishing pattern={args.pattern} at {args.rate} fps")

    topic_full = f"{args.topic_root}/{args.universe}"
    period = 1.0 / args.rate
    tick = 0
    try:
        while True:
            channels = build_frame(tick, args.pattern)
            payload = json.dumps({"timestamp": int(time.time() * 1000), "channels": channels})
            client.publish(topic_full, payload, qos=1, retain=False)
            if args.per_channel:
                for idx, value in enumerate(channels, start=1):
                    client.publish(f"{topic_full}/{idx}", str(value), qos=0, retain=False)
            tick += 1
            if tick % args.rate == 0:
                print(f"tick={tick}  first8={channels[:8]}")
            time.sleep(period)
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
