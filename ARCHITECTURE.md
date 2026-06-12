# Architektur und Design

## Überblick

Das Projekt folgt einer modularen Architektur mit klarer Trennung der Verantwortlichkeiten:

```
main.py
├── Config                    # Umgebungsvariablen & Validierung
├── OracleDatabase           # Datenbankverbindung & Queries
├── ConfigurationLoader      # YAML-Konfiguration laden
├── CSVProcessor             # CSV laden und validieren
├── ImportStrategy (abstakt)  # Interface für Import-Modi
│   ├── DeleteInsertStrategy  # Löschen & neu importieren
│   ├── InsertOnlyStrategy    # Nur neue Daten hinzufügen
│   └── UpsertStrategy        # Ersetzen nach unique_key
└── CSVImporter              # Orchestrierung & Hauptlogik
```

## Komponenten

### 1. Config
Verwaltet alle Konfigurationsquellen:
- Umgebungsvariablen aus `.env` oder Host-Umgebung
- Validierung der erforderlichen Einstellungen
- Default-Werte für optionale Parameter

```python
config = Config()
# Liest aus: ORACLE_USER, ORACLE_PASSWORD, IMPORT_MODE, etc.
```

### 2. OracleDatabase
Kapselt alle Datenbankoperationen:
- Verbindungsaufbau und -abbau
- Query-Ausführung
- Commits und Fehlerbehandlung
- Hilsfunktionen (count_rows, table_exists)

```python
db = OracleDatabase(config, logger)
db.connect()
db.execute_query("INSERT INTO table ...")
db.commit()
db.disconnect()
```

### 3. ConfigurationLoader
Lädt und validiert YAML-Konfigurationsdatei:
- Spalten-Mapping (CSV → Datenbank)
- Datentypen und Datumsformate
- Unique-Key für UPSERT
- Spalten für Update beim UPSERT

```yaml
columns:
  - csv_column: "id"
    db_column: "id"
    db_type: "INTEGER"
```

### 4. CSVProcessor
Verarbeitet CSV-Dateien:
- Lädt Datei mit pandas
- Validiert, dass alle erforderlichen Spalten vorhanden sind
- Konvertiert Daten basierend auf Konfiguration (z.B. Datumsformate)
- Bereitet Tuples für Datenbank vor

```python
processor = CSVProcessor('data.csv', logger)
df = processor.load()
rows = processor.get_data_for_insert(config)
```

### 5. ImportStrategy (Design Pattern: Strategy)
Abstrakte Basis-Klasse für verschiedene Import-Modi:

```python
class ImportStrategy:
    def execute(self, table_name, columns, rows) -> int:
        raise NotImplementedError
```

#### DeleteInsertStrategy
```
1. DELETE FROM table
2. INSERT Rows
```
- Komplett-Synchronisierung
- Genutzt für initiales Setup

#### InsertOnlyStrategy
```
1. INSERT Rows (ignoriere Duplikate)
```
- Inkrementeller Import
- Keine Duplikat-Prüfung

#### UpsertStrategy
```
1. FOR EACH row:
   a. DELETE WHERE unique_key = value
   b. INSERT row
2. COMMIT
```
- Datensätze basierend auf unique_key ersetzen
- Effiziente Synchronisierung

### 6. CSVImporter
Orchestriert den kompletten Workflow:
1. Datenbankverbindung
2. Laden der Konfiguration
3. Validierung der Tabelle
4. CSV-Verarbeitung
5. Strategie-Auswahl und Ausführung
6. Logging der Ergebnisse

```python
importer = CSVImporter(config, logger)
success = importer.run()
```

## Datenfluss

```
.env + Umgebungsvariablen
    ↓
Config (Validierung)
    ↓
config.yaml
    ↓
ConfigurationLoader (Validierung)
    ↓
CSV-Datei
    ↓
CSVProcessor (Validierung + Konvertierung)
    ↓
Rows (list of tuples)
    ↓
ImportStrategy.execute()
    ↓
OracleDatabase.execute_query()
    ↓
Oracle Datenbank
```

## Error Handling

Das Script validiert auf mehreren Ebenen:

### Startup-Validierung
- Alle erforderlichen Umgebungsvariablen sind gesetzt
- CSV-Datei existiert
- Konfigurationsdatei existiert und ist gültiges YAML

### Runtime-Validierung
- Datenbankverbindung kann hergestellt werden
- Zieltabelle existiert
- CSV-Spalten matchen Konfiguration
- Datum-Parsing erfolgreich

### Import-Validierung
- Jede Zeile wird einzeln validiert
- Fehlerhafte Zeilen werden geloggt, aber nicht blockieren
- Commits werden in Batches durchgeführt

## Performance-Optimierungen

### 1. Batch-Processing
```python
for i, row in enumerate(rows):
    cursor.execute(query, row)
    if (i + 1) % batch_size == 0:
        db.commit()  # Commit nach batch_size Zeilen
```
- Reduziert Overhead
- Größer batch_size = schneller (aber mehr Memory)
- Default: 1000

### 2. Pandas für CSV-Verarbeitung
- Schnelles Laden großer Dateien
- Automatische Typ-Inferenz
- Effiziente Daten-Manipulation

### 3. Prepared Statements
```python
cursor.execute("INSERT INTO table VALUES (:1, :2, :3)", row)
```
- Sicherer (SQL-Injection Schutz)
- Effizienter (gecacht)

## Logging

Das Script loggt auf mehreren Ebenen:

### INFO Level (Default)
- Verbindungsaufbau
- Datei-Laden
- Fortschritts-Updates
- Ergebnisse

### DEBUG Level (-e DEBUG=true)
- Detaillierte Validierung
- SQL-Statements
- Fehlerhafte Zeilen mit vollständigen Details

### Log-Dateien
- `csv_import.log` - Datei-basiert
- Console Output - Terminal

## Testing

Verwenden Sie `test_connection.py` zum Testen:

```bash
python test_connection.py
```

Dies:
- Testet Datenbankverbindung
- Zeigt Oracle-Systemzeit
- Listet verfügbare Tabellen auf
- Validiert Konfiguration

## Erweiterungspunkte

Das Design ermöglicht einfache Erweiterungen:

### Neue Import-Modi
```python
class CustomStrategy(ImportStrategy):
    def execute(self, table_name, columns, rows, config):
        # Implementierung
        pass
```

### Neue Spalten-Konvertierungen
In `CSVProcessor.get_data_for_insert()`:
```python
elif 'custom_format' in col_mapping:
    # Custom-Logik
```

### Andere Datenquellen
Neuer Processor statt `CSVProcessor`:
```python
class JSONProcessor(AbstractProcessor):
    def load(self):
        # Implementierung
```

## Dependencies

| Paket | Version | Zweck |
|-------|---------|-------|
| oracledb | 2.1.1 | Oracle-Treiber |
| pyyaml | 6.0.1 | YAML-Parsing |
| python-dotenv | 1.0.0 | .env-Datei laden |
| pandas | 2.1.3 | CSV-Verarbeitung |

## Sicherheit

### Best Practices

1. **Passwörter nie in Code-Repositories**
   - `.env` ist in `.gitignore`
   - Verwenden Sie Umgebungsvariablen in Produktionsumgebung

2. **SQL-Injection Schutz**
   - Alle Queries verwenden Prepared Statements

3. **Error-Handling**
   - Detaillierte Fehler werden geloggt
   - Keine sensitive Daten in Logs (Passwörter werden gefiltert)

4. **Batch-Commits**
   - Reduziert Datenbankbelastung
   - Rollback auf Batch-Ebene möglich

## Ressourcenverbrauch

### Memory
- Abhängig von CSV-Größe (pandas lädt alles in RAM)
- Bei sehr großen Dateien: CSV chunking hinzufügen

### Datenbank-Verbindungen
- Eine Verbindung pro Import
- Wird nach Abschluss geschlossen

### CPU/Netzwerk
- Batch-Commits reduzieren Netzwerk-Round-Trips
- Datumskonvertierung ist CPU-leicht
