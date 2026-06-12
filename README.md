# CSV to Oracle Database Importer

Ein Python-Skript zum Importieren von CSV-Daten in eine Oracle-Datenbank mit flexiblem Spalten-Mapping und mehreren Import-Modi. Das Script läuft in einem Docker-Container und wird über Umgebungsvariablen konfiguriert.

## Features

✅ **Flexible Spalten-Mapping** - Definieren Sie die Spalten-Zuordnung in einer YAML-Konfiguration
✅ **Mehrere Import-Modi:**
  - `DELETE_INSERT` - Löscht bestehende Daten und importiert die CSV neu
  - `INSERT_ONLY` - Fügt nur neue Datensätze hinzu
  - `UPSERT` - Ersetzt Datensätze basierend auf einem eindeutigen Schlüssel

✅ **Umgebungsvariablen-Konfiguration** - Vollständig über ENV-Variablen steuerbar
✅ **Batch-Processing** - Effiziente Verarbeitung großer Dateien
✅ **Detailliertes Logging** - Log-Dateien und Console-Output
✅ **Docker-Ready** - Enthalten ist ein komplettes Docker-Setup

## Installation

### Lokal

```bash
# Dependencies installieren
pip install -r requirements.txt

# .env Datei erstellen
cp .env.example .env
# Dann .env mit Ihren Datenbank-Zugangsdaten bearbeiten

# Script starten
python main.py
```

### Mit Docker

```bash
# Docker-Image erstellen
docker build -t csv-oracle-importer .

# Container starten
docker run --env-file .env \
  -v $(pwd)/data:/app/data \
  csv-oracle-importer
```

## Oracle Instant Client Setup

Das Script verwendet `oracledb.init_oracle_client()` zum Initialisieren des Oracle Instant Clients.

### Mit Docker

Es gibt mehrere Möglichkeiten, den Oracle Instant Client in Docker bereitzustellen:

#### Option 1: Instant Client im Dockerfile installieren (empfohlen)

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# System-Dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libaio1 \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Oracle Instant Client installieren
RUN mkdir -p /opt/oracle && \
    unzip -d /opt/oracle instantclient-basic-linux.x64-*.zip && \
    ln -s /opt/oracle/instantclient_* /opt/oracle/instantclient && \
    echo /opt/oracle/instantclient/lib > /etc/ld.so.conf.d/oracle-instantclient.conf && \
    ldconfig

# Weitere Konfiguration...
```

#### Option 2: Instant Client als Volume mounten

```bash
docker run --env-file .env \
  -v $(pwd)/data:/app/data \
  -v /path/to/instantclient:/opt/oracle/instantclient:ro \
  csv-oracle-importer
```

### Lokal / Systemweit

Installieren Sie den Oracle Instant Client für Ihr Betriebssystem:

**Linux (apt):**
```bash
# Instant Client Pakete installieren
sudo apt install oracle-instantclient-basic
sudo apt install oracle-instantclient-sqlplus

# oder manuell:
# 1. Von oracle.com herunterladen
# 2. Entpacken in /opt/oracle/instantclient
# 3. LD_LIBRARY_PATH setzen: export LD_LIBRARY_PATH=/opt/oracle/instantclient/lib:$LD_LIBRARY_PATH
```

**macOS:**
```bash
brew install oracle-instantclient
```

**Windows:**
Laden Sie den Instant Client von [oracle.com](https://www.oracle.com/database/technologies/instant-client.html) herunter und installieren Sie ihn.

## Konfiguration

### Umgebungsvariablen (.env oder -e Flag)

| Variable | Default | Beschreibung |
|----------|---------|-------------|
| `ORACLE_USER` | - | Oracle-Benutzername (erforderlich) |
| `ORACLE_PASSWORD` | - | Oracle-Passwort (erforderlich) |
| `ORACLE_HOST` | localhost | Oracle-Host |
| `ORACLE_PORT` | 1521 | Oracle-Port |
| `ORACLE_SERVICE_NAME` | ORCL | Oracle Service Name |
| `CSV_FILE_PATH` | ./data/input.csv | Pfad zur CSV-Datei |
| `CONFIG_FILE_PATH` | ./config.yaml | Pfad zur Konfigurationsdatei |
| `IMPORT_MODE` | INSERT_ONLY | Import-Modus (DELETE_INSERT, INSERT_ONLY, UPSERT) |
| `DEBUG` | false | Debug-Modus aktivieren |
| `BATCH_SIZE` | 1000 | Zeilen pro Batch-Commit |

### YAML-Konfiguration (config.yaml)

```yaml
database:
  table_name: users

columns:
  - csv_column: "id"            # Spaltenname in der CSV
    db_column: "id"             # Spaltenname in der Datenbank
    db_type: "INTEGER"          # Datentyp in der DB
    
  - csv_column: "username"
    db_column: "username"
    db_type: "VARCHAR2(100)"
    
  - csv_column: "email"
    db_column: "email"
    db_type: "VARCHAR2(255)"
    
  - csv_column: "created_at"
    db_column: "created_at"
    db_type: "DATE"
    date_format: "%Y-%m-%d"    # Optional: Datumsformat

# Eindeutiger Schlüssel für UPSERT-Modus
unique_key: "id"

# Optional: Spalten, die beim Update aktualisiert werden (leer = alle außer unique_key)
upsert_columns: []
```

## Import-Modi

### 1. DELETE_INSERT
Löscht alle bestehenden Daten aus der Tabelle und importiert die CSV von vorne.

```bash
docker run --env-file .env -e IMPORT_MODE=DELETE_INSERT \
  -v $(pwd)/data:/app/data \
  csv-oracle-importer
```

**Wann verwenden:** Erste Befüllung, komplette Synchronisierung

### 2. INSERT_ONLY
Fügt nur neue Datensätze hinzu. Bestehende Daten bleiben unverändert.

```bash
docker run --env-file .env -e IMPORT_MODE=INSERT_ONLY \
  -v $(pwd)/data:/app/data \
  csv-oracle-importer
```

**Wann verwenden:** Inkrementeller Import von neuen Datensätzen

### 3. UPSERT
Ersetzt Datensätze basierend auf dem eindeutigen Schlüssel aus der Konfiguration.

```bash
docker run --env-file .env -e IMPORT_MODE=UPSERT \
  -v $(pwd)/data:/app/data \
  csv-oracle-importer
```

**Konfiguration in config.yaml:**
```yaml
unique_key: "id"              # Spalte mit eindeutigem Wert
upsert_columns: ["username"]  # Spalten zum Update (optional, leer = alle außer unique_key)
```

**Wann verwenden:** Synchronisierung von Datensätzen, Aktualisierung vorhandener Daten

## Beispiel: Kompletter Workflow

### 1. CSV-Datei vorbereiten

`data/users.csv`:
```csv
id,username,email,created_at
1,alice,alice@example.com,2024-01-15
2,bob,bob@example.com,2024-01-16
3,charlie,charlie@example.com,2024-01-17
```

### 2. config.yaml anpassen

```yaml
database:
  table_name: users

columns:
  - csv_column: "id"
    db_column: "user_id"
    db_type: "INTEGER"
  
  - csv_column: "username"
    db_column: "user_name"
    db_type: "VARCHAR2(100)"
  
  - csv_column: "email"
    db_column: "email_address"
    db_type: "VARCHAR2(255)"
  
  - csv_column: "created_at"
    db_column: "created_date"
    db_type: "DATE"
    date_format: "%Y-%m-%d"

unique_key: "user_id"
upsert_columns: ["user_name", "email_address"]
```

### 3. .env vorbereiten

```bash
cp .env.example .env
# Bearbeiten Sie .env mit Ihren Datenbank-Zugangsdaten
```

### 4. Docker-Container starten

```bash
# Erstes Mal: Delete und Insert aller Daten
docker run --env-file .env \
  -e IMPORT_MODE=DELETE_INSERT \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/config.yaml:/app/config.yaml \
  csv-oracle-importer

# Später: Nur neue Datensätze hinzufügen oder bestehende aktualisieren
docker run --env-file .env \
  -e IMPORT_MODE=UPSERT \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/config.yaml:/app/config.yaml \
  csv-oracle-importer
```

## Logging

Das Script erstellt eine `csv_import.log`-Datei mit detaillierten Informationen zum Import-Prozess.

Debug-Modus aktivieren für mehr Details:

```bash
docker run --env-file .env \
  -e DEBUG=true \
  -v $(pwd)/data:/app/data \
  csv-oracle-importer
```

## Fehlerbehandlung

Das Script validiert:
- ✓ Existenz der CSV-Datei
- ✓ Existenz der Konfigurationsdatei
- ✓ Alle erforderlichen CSV-Spalten sind vorhanden
- ✓ Die Ziel-Tabelle in der Datenbank existiert
- ✓ Datenbankverbindung kann hergestellt werden

## Performance-Tipps

1. **BATCH_SIZE anpassen** - Für sehr große Dateien:
   ```bash
   docker run --env-file .env \
     -e BATCH_SIZE=5000 \
     -v $(pwd)/data:/app/data \
     csv-oracle-importer
   ```

2. **Parallel-Imports mit mehreren Modi** - Sie können mehrere Container-Instanzen mit unterschiedlichen CSV-Dateien starten.

3. **Datum-Parsing optimieren** - Stellen Sie sicher, dass das `date_format` in der Konfiguration korrekt ist.

## Troubleshooting

### "Fehler beim Verbinden: ORA-12514"
- Service Name in der Datenbank-Verbindung ist falsch
- Überprüfen Sie `ORACLE_SERVICE_NAME`

### "Datenbankverbindung geschlossen" während des Imports
- Timeout der Datenbankverbindung
- Versuchen Sie, `BATCH_SIZE` zu reduzieren

### "CSV-Datei nicht gefunden"
- Stellen Sie sicher, dass das Volume richtig mounted ist:
  ```bash
  -v $(pwd)/data:/app/data
  ```

### Datum-Parsing fehlgeschlagen
- Überprüfen Sie das Format in der CSV und in `config.yaml`:
  ```yaml
  date_format: "%Y-%m-%d"  # oder "%d.%m.%Y" für deutsches Format
  ```

### Oracle Instant Client Fehler

#### "Error while trying to retrieve text for error ORA-21561"
Dies ist oft ein Problem mit dem Oracle Instant Client. Stellen Sie sicher:
1. Der Instant Client ist im Verzeichnis `/opt/oracle/instantclient` vorhanden
2. Die erforderlichen Dateien (`libclntsh.so`, `libnnz*.so`) sind dort
3. Alle Dependencies sind installiert: `apt-get install -y libaio1`

```bash
# Überprüfen Sie die Instant Client Installation
ls -la /opt/oracle/instantclient/
# Sollte enthalten: libclntsh.so, libnnz*, libsqlplus.so, etc.
```

#### "lib_dir not found" oder "cannot open shared object file"
1. Überprüfen Sie den Pfad in `oracledb.init_oracle_client(lib_dir="/opt/oracle/instantclient")`
2. Für Container: Stellen Sie sicher, dass das Volume richtig mounted ist
3. Testen Sie mit: `python test_connection.py`

```bash
# Docker-Container mit Volume
docker run --env-file .env \
  -v /path/to/instantclient:/opt/oracle/instantclient:ro \
  csv-oracle-importer
```

## Lizenz

MIT