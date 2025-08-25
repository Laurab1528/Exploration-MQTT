import unittest
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

class TestMQTTPostgres(unittest.TestCase):
    def setUp(self):
        self.conn = psycopg2.connect(
            host=os.getenv('DB_HOST'),
            port=int(os.getenv('DB_PORT')),
            dbname=os.getenv('DB_NAME'),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD')
        )
        self.cur = self.conn.cursor()

    def tearDown(self):
        self.cur.close()
        self.conn.close()

    def test_connection(self):
        self.cur.execute("SELECT 1;")
        self.assertEqual(self.cur.fetchone()[0], 1)

    def test_insert_and_query(self):
        topic = os.getenv('MQTT_TOPIC')
        payload = '{"sensor_id": "test", "value": 999}'
        self.cur.execute(
            "INSERT INTO mqtt_messages (topic, payload) VALUES (%s, %s) RETURNING id;",
            (topic, payload)
        )
        inserted_id = self.cur.fetchone()[0]
        self.conn.commit()
        self.cur.execute("SELECT topic, payload FROM mqtt_messages WHERE id = %s;", (inserted_id,))
        row = self.cur.fetchone()
        self.assertEqual(row[0], topic)
        self.assertEqual(row[1], payload)

if __name__ == '__main__':
    unittest.main()
