import json
import psycopg2
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
import os

load_dotenv()
def create_table_if_not_exists():
    conn = get_db_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS mqtt_messages (
            id SERIAL PRIMARY KEY,
            topic TEXT NOT NULL,
            payload JSONB NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    cur.close()
    conn.close()
DB_CONFIG = {
    'host': os.getenv('DB_HOST'),
    'port': int(os.getenv('DB_PORT', 5433)),
    'dbname': os.getenv('POSTGRES_DB'),
    'user': os.getenv('POSTGRES_USER'),
    'password': os.getenv('POSTGRES_PASSWORD')
}

  

MQTT_BROKER = os.getenv('MQTT_BROKER')
MQTT_PORT = int(os.getenv('MQTT_PORT', 1883))
MQTT_TOPIC = os.getenv('MQTT_TOPIC')
MQTT_USERNAME = os.getenv('MQTT_USERNAME')
MQTT_PASSWORD = os.getenv('MQTT_PASSWORD')

# Conexión a PostgreSQL
def get_db_conn():
    return psycopg2.connect(**DB_CONFIG)

def insert_message(topic, payload):
    """
    Insert a message into the database using the most reliable approach possible.
    """
    conn = None
    try:
        conn = get_db_conn()
        cur = conn.cursor()
        
        # APPROACH 1: Store topic as string and payload as hex string in TEXT columns
        # This completely avoids any encoding/decoding issues
        hex_payload = payload.hex() if isinstance(payload, bytes) else str(payload).encode().hex()
        
        # Construct a new SQL statement that explicitly casts the payload to JSONB
        # after converting from a hex string representation
        if isinstance(payload, bytes):
            try:
                # First try to decode to UTF-8 for normal JSON
                json_str = payload.decode('utf-8')
                # Test if it's valid JSON
                json.loads(json_str)
                # It's valid JSON, insert it directly
                cur.execute(
                    "INSERT INTO mqtt_messages (topic, payload) VALUES (%s, %s::jsonb)",
                    (topic, json_str)
                )
                print("Successfully inserted valid JSON payload")
            except Exception as e:
                print(f"Falling back to raw storage: {e}")
                # Store as hex string with metadata
                metadata = {
                    "raw_hex": hex_payload,
                    "encoding": "hex",
                    "original_type": str(type(payload))
                }
                cur.execute(
                    "INSERT INTO mqtt_messages (topic, payload) VALUES (%s, %s::jsonb)",
                    (topic, json.dumps(metadata))
                )
                print("Successfully inserted hex encoded payload")
        else:
            # If payload is already a string, try direct insertion
            cur.execute(
                "INSERT INTO mqtt_messages (topic, payload) VALUES (%s, %s::jsonb)",
                (topic, payload if isinstance(payload, str) else json.dumps({"data": str(payload)}))
            )
            print("Successfully inserted string payload")
            
        conn.commit()
        cur.close()
    except Exception as e:
        print(f"DB Error: {e}")
        print(f"Full error details: {type(e).__name__}, {str(e)}")
        # Print the connection parameters for debugging
        print(f"DB Connection params: {DB_CONFIG}")
    finally:
        if conn:
            conn.close()

# Callbacks de MQTT
def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"Connected with result code {reason_code}")
    client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    print(f"Received message on {msg.topic}: {msg.payload}")
    # Debug the payload in different formats
    print(f"Type of payload: {type(msg.payload)}")
    print(f"Hex representation: {msg.payload.hex()}")
    try:
        utf8_payload = msg.payload.decode('utf-8')
        print(f"UTF-8 decoded: {utf8_payload}")
    except UnicodeDecodeError as e:
        print(f"Cannot decode as UTF-8: {e}")
        try:
            latin1_payload = msg.payload.decode('latin1')
            print(f"Latin-1 decoded: {latin1_payload}")
        except Exception as e2:
            print(f"Cannot decode as Latin-1: {e2}")
    
    # Pass the raw payload to insert_message
    insert_message(msg.topic, msg.payload)

def main():
    # Use the new MQTT client API (protocol v5)
    create_table_if_not_exists()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.tls_set()  # Habilita conexión segura TLS/SSL
    if MQTT_USERNAME and MQTT_PASSWORD:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_forever()
    except Exception as e:
        print(f"MQTT Error: {e}")

if __name__ == "__main__":
    main()
