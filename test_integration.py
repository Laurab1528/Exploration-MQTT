import unittest
import threading
import time
import json
import os
from dotenv import load_dotenv
import psycopg2
import paho.mqtt.client as mqtt

load_dotenv()

DB_CONFIG = {
    'host': os.getenv('DB_HOST'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'dbname': os.getenv('DB_NAME'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD')
}

MQTT_BROKER = os.getenv('MQTT_BROKER')
MQTT_PORT = int(os.getenv('MQTT_PORT', 8883))
MQTT_TOPIC = os.getenv('MQTT_TOPIC')
MQTT_USERNAME = os.getenv('MQTT_USERNAME')
MQTT_PASSWORD = os.getenv('MQTT_PASSWORD')

TEST_MESSAGES = [
    {"sensor_id": "test_temp", "value": 99.9},
    {"sensor_id": "test_hum", "value": 88.8},
    {"sensor_id": "test_pres", "value": 77.7}
]

received_messages = []

# Subscriber callback
def on_connect(client, userdata, flags, rc):
    client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    payload = msg.payload.decode()
    received_messages.append(payload)
    # Insert into DB for test
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO mqtt_messages (topic, payload) VALUES (%s, %s)",
        (msg.topic, payload)
    )
    conn.commit()
    cur.close()
    conn.close()

class TestMQTTIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Clean table before test
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute("DELETE FROM mqtt_messages WHERE topic = %s", (MQTT_TOPIC,))
        conn.commit()
        cur.close()
        conn.close()
        # Start subscriber in a thread
        cls.subscriber = mqtt.Client()
        cls.subscriber.tls_set()
        if MQTT_USERNAME and MQTT_PASSWORD:
            cls.subscriber.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
        cls.subscriber.on_connect = on_connect
        cls.subscriber.on_message = on_message
        cls.subscriber.connect(MQTT_BROKER, MQTT_PORT, 60)
        cls.sub_thread = threading.Thread(target=cls.subscriber.loop_forever)
        cls.sub_thread.daemon = True
        cls.sub_thread.start()
        time.sleep(2)  # Wait for connection

    @classmethod
    def tearDownClass(cls):
        cls.subscriber.disconnect()
        cls.sub_thread.join(timeout=1)

    def test_publish_and_receive(self):
        publisher = mqtt.Client()
        publisher.tls_set()
        if MQTT_USERNAME and MQTT_PASSWORD:
            publisher.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
        publisher.connect(MQTT_BROKER, MQTT_PORT, 60)
        publisher.loop_start()
        for msg in TEST_MESSAGES:
            payload = json.dumps(msg)
            publisher.publish(MQTT_TOPIC, payload)
            time.sleep(1)
        publisher.loop_stop()
        publisher.disconnect()
        time.sleep(2)  # Wait for subscriber to process
        # Check received messages
        self.assertEqual(len(received_messages), 3)
        # Check DB
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute("SELECT payload FROM mqtt_messages WHERE topic = %s ORDER BY id ASC", (MQTT_TOPIC,))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        db_payloads = [row[0] for row in rows]
        for msg in TEST_MESSAGES:
            self.assertIn(json.dumps(msg), db_payloads)
        print("Mensajes en la tabla:")
        for payload in db_payloads:
            print(payload)

if __name__ == "__main__":
    unittest.main()
