import paho.mqtt.client as mqtt
import time
import json
from dotenv import load_dotenv
import os

load_dotenv()
MQTT_BROKER = os.getenv("MQTT_BROKER")
MQTT_PORT = int(os.getenv("MQTT_PORT", 8883))
MQTT_TOPIC = os.getenv("MQTT_TOPIC")
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "mqtt")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "12345")

messages = [
    {"sensor_id": "temp_01", "value": 25.5},
    {"sensor_id": "hum_01", "value": 60.2},
    {"sensor_id": "pres_01", "value": 1013}
]

def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"Connected with result code {reason_code}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.tls_set()  # Habilita conexión segura TLS/SSL
client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)  # Usuario y contraseña desde .env
client.on_connect = on_connect
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_start()

for msg in messages:
    payload = json.dumps(msg)
    result = client.publish(MQTT_TOPIC, payload)
    status = result[0]
    if status == 0:
        print(f"Sent `{payload}` to topic `{MQTT_TOPIC}`")
    else:
        print(f"Failed to send message to topic {MQTT_TOPIC}")
    time.sleep(1)

client.loop_stop()
client.disconnect()
