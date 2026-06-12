# Quick Start Guide

## 1. Voraussetzungen

- Docker und Docker Compose (oder lokal: Python 3.9+, Oracle-Datenbank erreichbar)
- CSV-Datei mit zu importierenden Daten
- Oracle-Datenbank-Zugangsdaten
- **Oracle Instant Client** (siehe Abschnitt 1.5)

## 1.5 Oracle Instant Client Installation

Das Script erfordert Oracle Instant Client zur Verbindung mit der Datenbank.

### Docker: Instant Client im Image installieren

Bearbeiten Sie das `Dockerfile` und aktivieren Sie die Instant Client Installation:

```dockerfile
# Oracle Instant Client installieren (uncomment diese Zeilen)
RUN mkdir -p /opt/oracle && \
    unzip -d /opt/oracle instantclient-basic-linux.x64-*.zip && \
    echo /opt/oracle/instantclient_*/lib > /etc/ld.so.conf.d/oracle-instantclient.conf && \
    ldconfig
```

Oder laden Sie ein vorgefertigtes Docker-Image mit Instant Client herunter.

### Lokal: Instant Client installieren

**Ubuntu/Debian:**
```bash
# Option 1: Via apt (wenn in Ihrem Repository vorhanden)
sudo apt install oracle-instantclient-basic

# Option 2: Manuell von oracle.com herunterladen
# 1. Download: https://www.oracle.com/database/technologies/instant-client.html
# 2. Entpacken: unzip instantclient-basic-linux.x64-*.zip -d /opt/oracle/
# 3. Symlink: ln -s instantclient_* /opt/oracle/instantclient
# 4. Library Path: export LD_LIBRARY_PATH=/opt/oracle/instantclient/lib:$LD_LIBRARY_PATH
```

**macOS:**
```bash
brew install oracle-instantclient
```

## 2. Schneller Start (Docker)

### Schritt 1: .env Datei erstellen

```bash
cp .env.example .env
```

Bearbeiten Sie `.env` mit Ihren Oracle-Datenbank-Zugangsdaten:

```env
ORACLE_USER=your_username
ORACLE_PASSWORD=your_password
ORACLE_HOST=your_oracle_host
ORACLE_PORT=1521
ORACLE_SERVICE_NAME=ORCL
```

### Schritt 2: CSV-Datei vorbereiten

Speichern Sie Ihre CSV-Datei unter `data/input.csv`:

```csv
id,username,email,created_at
1,alice,alice@example.com,2024-01-15
2,bob,bob@example.com,2024-01-16
```

### Schritt 3: config.yaml anpassen

Bearbeiten Sie `config.yaml` für Ihr Spalten-Mapping:

```yaml
database:
  table_name: your_table_name  # Name der Ziel-Tabelle

columns:
  - csv_column: "id"
    db_column: "id"
    db_type: "INTEGER"
  
  - csv_column: "username"
    db_column: "username"
    db_type: "VARCHAR2(100)"
  
  - csv_column: "email"
    db_column: "email"
    db_type: "VARCHAR2(255)"
  
  - csv_column: "created_at"
    db_column: "created_at"
    db_type: "DATE"
    date_format: "%Y-%m-%d"

unique_key: "id"  # Für UPSERT-Modus
upsert_columns: []
```

### Schritt 4: Datenbankverbindung testen

```bash
# Mit Docker
docker run --env-file .env \
  -v $(pwd):/app \
  python:3.11 \
  bash -c "cd /app && pip install -r requirements.txt && python test_connection.py"

# Oder lokal
pip install -r requirements.txt
python test_connection.py
```

### Schritt 5: Import ausführen

```bash
# Mit Docker Compose
docker-compose up

# Oder mit docker run
docker build -t csv-oracle-importer .
docker run --env-file .env \
  -e IMPORT_MODE=INSERT_ONLY \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/config.yaml:/app/config.yaml \
  csv-oracle-importer
```

## 3. Unterschiedliche Import-Modi

### DELETE_INSERT (Alles löschen und neu importieren)

```bash
docker run --env-file .env \
  -e IMPORT_MODE=DELETE_INSERT \
  -v $(pwd)/data:/app/data \
  csv-oracle-importer
```

### INSERT_ONLY (Nur neue Datensätze hinzufügen)

```bash
docker run --env-file .env \
  -e IMPORT_MODE=INSERT_ONLY \
  -v $(pwd)/data:/app/data \
  csv-oracle-importer
```

### UPSERT (Datensätze ersetzen basierend auf unique_key)

```bash
docker run --env-file .env \
  -e IMPORT_MODE=UPSERT \
  -v $(pwd)/data:/app/data \
  csv-oracle-importer
```

## 4. Lokale Installation (ohne Docker)

```bash
# Virtual Environment erstellen
python -m venv venv
source venv/bin/activate  # oder "venv\Scripts\activate" auf Windows

# Dependencies installieren
pip install -r requirements.txt

# .env erstellen und bearbeiten
cp .env.example .env
# Bearbeiten Sie .env mit Ihren Datenbank-Zugangsdaten

# Datenbankverbindung testen
python test_connection.py

# Import ausführen
IMPORT_MODE=INSERT_ONLY python main.py
```

## 5. Häufige Probleme

### ❌ "Datenbankverbindung fehlgeschlagen"

1. Überprüfen Sie Datenbank-Zugangsdaten in `.env`
2. Testen Sie mit `python test_connection.py`
3. Stellen Sie sicher, dass die Datenbank erreichbar ist

### ❌ "Spalte nicht gefunden"

1. Überprüfen Sie die Spalten-Namen in `config.yaml`
2. Stellen Sie sicher, dass die Spalten in der CSV und der Datenbank vorhanden sind

### ❌ "Tabellenname nicht gefunden"

1. Überprüfen Sie den `table_name` in `config.yaml`
2. Die Tabelle muss vorher in der Datenbank erstellt werden

### ❌ "Datum-Parsing fehlgeschlagen"

1. Überprüfen Sie das `date_format` in `config.yaml`
   - `%Y-%m-%d` für `2024-01-15`
   - `%d.%m.%Y` für `15.01.2024`
   - `%Y-%m-%d %H:%M:%S` für `2024-01-15 14:30:00`

## 6. Nächste Schritte

- Lesen Sie die ausführliche [README.md](README.md) für alle Features
- Schauen Sie sich [config.yaml](config.yaml) für erweiterte Konfiguration an
- Prüfen Sie die Logs in `csv_import.log` bei Fehlern

## 7. Debugging

Debug-Modus aktivieren für detaillierte Logs:

```bash
docker run --env-file .env \
  -e DEBUG=true \
  -v $(pwd)/data:/app/data \
  csv-oracle-importer
```

Die Logs werden auf der Konsole angezeigt und in `csv_import.log` gespeichert.
