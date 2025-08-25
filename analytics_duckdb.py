import duckdb
import psycopg2
import os
import json
from dotenv import load_dotenv
load_dotenv()


DB_CONFIG = {
    'host': os.getenv('DB_HOST'),
    'port': int(os.getenv('DB_PORT', 5433)),
    'dbname': os.getenv('POSTGRES_DB'),
    'user': os.getenv('POSTGRES_USER'),
    'password': os.getenv('POSTGRES_PASSWORD')
}

def fetch_messages():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT payload FROM mqtt_messages;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    messages = []
    for row in rows:
        payload = row[0]
        if isinstance(payload, dict):
            payload_str = json.dumps(payload)
        else:
            payload_str = str(payload)
        messages.append(payload_str)
    return messages

def count_e(messages):
    con = duckdb.connect()
    con.execute("CREATE TABLE messages (payload TEXT);")
    for msg in messages:
        con.execute("INSERT INTO messages VALUES (?);", [msg])
    result = con.execute("""
        SELECT SUM(LENGTH(payload) - LENGTH(REPLACE(payload, 'e', ''))) AS e_count FROM messages;
    """).fetchone()[0]
    con.close()
    return result

if __name__ == "__main__":
    msgs = fetch_messages()
    total_e = count_e(msgs)
    print(f"Total de letras 'e' en los mensajes publicados: {total_e}")
