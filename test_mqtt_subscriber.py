import paho.mqtt.client as mqtt_client
import json

def on_connect(client, userdata, connect_flags, reason_code, properties=None):
    print(f"Connected with code {reason_code}")
    client.subscribe("dmx/#", qos=1)

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        # Try to parse as JSON for full frames
        data = json.loads(payload)
        print(f"Topic: {msg.topic} | Channels: {len(data.get('channels', []))} | Data: {payload[:80]}...")
    except:
        # It's a single channel value
        print(f"Topic: {msg.topic} | Value: {payload}")

client = mqtt_client.Client(callback_api_version=mqtt_client.CallbackAPIVersion.VERSION1, client_id="test_sub")
client.on_connect = on_connect
client.on_message = on_message

print("Connecting to MQTT broker...")
client.connect("localhost", 1883)
client.loop_forever()
