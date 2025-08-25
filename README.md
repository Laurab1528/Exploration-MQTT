# Real-Time IoT Data Ingestion with MQTT and PostgreSQL

This project demonstrates a simple IoT data ingestion pipeline using Python, MQTT, and PostgreSQL. Devices publish data to a public MQTT broker, and a subscriber service receives and stores these messages in a PostgreSQL database for later analysis.

## Architecture
 - **Analytics (`analytics_duckdb.py`)**: Computes analytics on the stored messages using DuckDB (e.g., count of letter 'e').

## Setup

### 1. Clone the repository


```

# Clone or copy the project files to your local machine
```

Esto mostrará cuántas veces aparece la letra 'e' en los mensajes publicados.
### 2. Install dependencies

pip install -r requirements.txt
# Or manually:
pip install paho-mqtt psycopg2-binary python-dotenv
 - Ejecutar análisis de mensajes con DuckDB:
   ```
   python analytics_duckdb.py
   ```
```

### 3. Configure environment variables

Edit the `.env` file with your settings:
```
DB_HOST=localhost
DB_PORT=5433
DB_NAME=mqtt_db
DB_USER=mqtt
DB_PASSWORD=12345
MQTT_BROKER=affe1a7f.ala.us-east-1.emqxsl.com
MQTT_PORT=8883
MQTT_TOPIC=/laura/data_challenge/messages
MQTT_USERNAME=mqtt
MQTT_PASSWORD=12345
```

### 4. Run PostgreSQL in Docker

```
docker run --name mqtt-postgres -e POSTGRES_DB=mqtt_db -e POSTGRES_USER=mqtt -e POSTGRES_PASSWORD=12345 -p 5433:5432 -d postgres:latest
```

Create the table:
```
docker exec -it mqtt-postgres psql -U mqtt -d mqtt_db
CREATE TABLE mqtt_messages (
    id SERIAL PRIMARY KEY,
    topic TEXT NOT NULL,
    payload JSONB NOT NULL,
    received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 5. Run the subscriber

```
python subscriber.py
```

### 6. Run the publisher

```
python publisher.py
```

### 7. Run integration tests

```
python test_integration.py
```

## How it works
- The publisher sends three test messages to the MQTT topic.
- The subscriber receives each message and stores it in the PostgreSQL database.
- The integration test validates the full flow and prints the stored messages.

## Useful commands
- Query messages in PostgreSQL:
  ```
  docker exec -it mqtt-postgres psql -U mqtt -d mqtt_db -c "SELECT * FROM mqtt_messages;"
  ```

## Requirements
- Python 3.8+
- Docker
- PostgreSQL
- MQTT broker (EMQX Cloud or public broker)

## Notes
- All configuration is managed via the `.env` file.
- TLS/SSL is enabled for secure MQTT connections.
- User and password for MQTT are required for EMQX Cloud.

---
Feel free to modify the topic, credentials, or test messages as needed for your own experiments.
