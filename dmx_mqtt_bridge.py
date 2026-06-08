import argparse
import json
import logging
import serial
import struct
import time
from paho.mqtt import client as mqtt_client

DMX_USB_PRO_START = 0x7E
DMX_USB_PRO_END = 0xE7

# Command labels are from ENTTEC DMX USB Pro protocol.
# For DMX input, devices normally stream incoming packets using label 0x05 / 0x07.
LABEL_DMX_IN = 0x05
LABEL_DMX_OUT = 0x06

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


def open_enttec_serial(port: str, baudrate: int = 57600, timeout: float = 0.5) -> serial.Serial:
    """Open the ENTTEC DMX USB Pro serial port."""
    ser = serial.Serial(port=port, baudrate=baudrate, bytesize=serial.EIGHTBITS,
                        parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_TWO,
                        timeout=timeout)
    logging.info("Opened serial port %s at %d bps", port, baudrate)
    return ser


def find_frame(buffer: bytearray):
    """Return (start_index, end_index) for first complete frame or None."""
    try:
        start = buffer.index(DMX_USB_PRO_START)
    except ValueError:
        return None
    try:
        end = buffer.index(DMX_USB_PRO_END, start + 1)
    except ValueError:
        return None
    return start, end


def parse_enttec_frame(frame: bytes):
    """Parse a raw ENTTEC frame and return label + payload."""
    if len(frame) < 5 or frame[0] != DMX_USB_PRO_START or frame[-1] != DMX_USB_PRO_END:
        raise ValueError("Invalid ENTTEC frame")

    label = frame[1]
    length = frame[2] | (frame[3] << 8)
    payload = frame[4:-1]
    if len(payload) != length:
        raise ValueError(f"Bad payload length {len(payload)} vs expected {length}")
    return label, payload


def unpack_dmx_frame(payload: bytes):
    """Return DMX channel array from payload."""
    # DMX USB Pro payload for a DMX frame typically starts with one byte for start code,
    # followed by up to 512 channel values.
    if not payload:
        return []
    start_code = payload[0]
    channels = list(payload[1:])
    return start_code, channels


def publish_dmx_frame(client: mqtt_client.Client, topic_root: str, universe: int, channels: list[int]):
    topic_full = f"{topic_root}/{universe}"
    payload = json.dumps({"timestamp": int(time.time() * 1000), "channels": channels})
    client.publish(topic_full, payload, qos=1, retain=False)
    logging.debug("Published %d-channel DMX frame to %s", len(channels), topic_full)

    # Also publish individual channel topics if you want per-channel subscriptions.
    for idx, value in enumerate(channels, start=1):
        channel_topic = f"{topic_root}/{universe}/{idx}"
        client.publish(channel_topic, str(value), qos=0, retain=False)


def mqtt_connect(broker: str, port: int, client_id: str) -> mqtt_client.Client:
    client = mqtt_client.Client(callback_api_version=mqtt_client.CallbackAPIVersion.VERSION1, client_id=client_id)
    client.connect(broker, port)
    client.loop_start()
    logging.info("Connected to MQTT broker %s:%d", broker, port)
    return client


def request_dmx_input(ser: serial.Serial):
    """Send a request packet that may tell the device to stream DMX input."""
    # Many ENTTEC DMX USB Pro devices will stream DMX input automatically.
    # If the device requires explicit request, this is the generic packet format.
    # Official protocol docs should be consulted for your model.
    packet = bytearray([DMX_USB_PRO_START, LABEL_DMX_IN, 0x00, 0x00, DMX_USB_PRO_END])
    ser.write(packet)
    ser.flush()
    logging.info("Sent DMX input request packet")


def run_bridge(args):
    ser = open_enttec_serial(args.port)
    mqtt = mqtt_connect(args.mqtt_broker, args.mqtt_port, args.mqtt_client_id)
    buffer = bytearray()

    if args.request_input:
        request_dmx_input(ser)

    while True:
        data = ser.read(1024)
        if data:
            buffer.extend(data)
            while True:
                frame_bounds = find_frame(buffer)
                if not frame_bounds:
                    break
                start, end = frame_bounds
                frame = bytes(buffer[start:end + 1])
                del buffer[:end + 1]
                try:
                    label, payload = parse_enttec_frame(frame)
                except ValueError as e:
                    logging.warning("Discarding invalid frame: %s", e)
                    continue

                if label not in (LABEL_DMX_IN, LABEL_DMX_OUT):
                    logging.debug("Skipping ENTTEC frame label=%02X", label)
                    continue

                start_code, channels = unpack_dmx_frame(payload)
                logging.info("Got DMX frame label=%02X start_code=%02X channels=%d", label, start_code, len(channels))
                publish_dmx_frame(mqtt, args.topic_root, args.universe, channels)
        else:
            time.sleep(0.01)


def main():
    parser = argparse.ArgumentParser(description="ENTTEC DMX USB Pro -> MQTT bridge")
    parser.add_argument("--port", required=True, help="COM port for ENTTEC DMX USB Pro (e.g. COM3)")
    parser.add_argument("--mqtt-broker", default="localhost", help="MQTT broker address")
    parser.add_argument("--mqtt-port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--mqtt-client-id", default="dmx-bridge", help="MQTT client ID")
    parser.add_argument("--topic-root", default="dmx", help="MQTT topic root")
    parser.add_argument("--universe", type=int, default=1, help="DMX universe number")
    parser.add_argument("--request-input", action="store_true", help="Send a request packet to start DMX input streaming")
    args = parser.parse_args()
    run_bridge(args)


if __name__ == "__main__":
    main()
