#!/usr/bin/env python3
"""
CSV to Oracle Database Import Script
Importiert Daten aus einer CSV-Datei in eine Oracle-Datenbank
mit flexiblem Spalten-Mapping und verschiedenen Import-Modi.
"""

import os
import sys
import logging
import yaml
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

try:
    import oracledb
except ImportError:
    print("Error: oracledb not installed. Please run: pip install oracledb")
    sys.exit(1)

try:
    from dotenv import load_dotenv
except ImportError:
    print("Error: python-dotenv not installed. Please run: pip install python-dotenv")
    sys.exit(1)


# ============================================================================
# KONFIGURATION UND LOGGING
# ============================================================================

class Config:
    """Verwaltet Konfiguration aus Umgebungsvariablen und Datei"""
    
    def __init__(self):
        # Lade .env Datei falls vorhanden
        if Path('.env').exists():
            load_dotenv('.env')
        
        # Datenbank-Konfiguration
        self.oracle_user = os.getenv('ORACLE_USER', '').strip()
        self.oracle_password = os.getenv('ORACLE_PASSWORD', '').strip()
        self.oracle_host = os.getenv('ORACLE_HOST', 'localhost')
        self.oracle_port = int(os.getenv('ORACLE_PORT', '1521'))
        self.oracle_service_name = os.getenv('ORACLE_SERVICE_NAME', 'ORCL')
        
        # Datei-Pfade
        self.csv_file_path = os.getenv('CSV_FILE_PATH', './data/input.csv')
        self.config_file_path = os.getenv('CONFIG_FILE_PATH', './config.yaml')
        
        # Import-Modus
        self.import_mode = os.getenv('IMPORT_MODE', 'INSERT_ONLY').upper()
        if self.import_mode not in ['DELETE_INSERT', 'INSERT_ONLY', 'UPSERT']:
            raise ValueError(f"Invalid IMPORT_MODE: {self.import_mode}")
        
        # Weitere Optionen
        self.debug = os.getenv('DEBUG', 'false').lower() == 'true'
        self.batch_size = int(os.getenv('BATCH_SIZE', '1000'))
        
        self.validate()
    
    def validate(self):
        """Validiert die Konfiguration"""
        if not self.oracle_user or not self.oracle_password:
            raise ValueError("ORACLE_USER und ORACLE_PASSWORD müssen gesetzt sein")
        
        if not Path(self.csv_file_path).exists():
            raise FileNotFoundError(f"CSV-Datei nicht gefunden: {self.csv_file_path}")
        
        if not Path(self.config_file_path).exists():
            raise FileNotFoundError(f"Konfigurationsdatei nicht gefunden: {self.config_file_path}")


def setup_logging(debug: bool = False) -> logging.Logger:
    """Konfiguriert Logging"""
    log_level = logging.DEBUG if debug else logging.INFO
    
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('csv_import.log')
        ]
    )
    
    return logging.getLogger(__name__)


# ============================================================================
# ORACLE DATENBANK-VERWALTUNG
# ============================================================================

class OracleDatabase:
    """Verwaltet die Verbindung zur Oracle-Datenbank"""
    
    def __init__(self, config: Config, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.connection = None
    
    def connect(self) -> bool:
        """Stellt Verbindung zur Datenbank her"""
        try:
            self.logger.info(f"Verbinde zu Oracle: {self.config.oracle_host}:{self.config.oracle_port}/{self.config.oracle_service_name}")
            
            dsn = oracledb.makedsn(
                self.config.oracle_host,
                self.config.oracle_port,
                service_name=self.config.oracle_service_name
            )
            
            self.connection = oracledb.connect(
                user=self.config.oracle_user,
                password=self.config.oracle_password,
                dsn=dsn
            )
            
            self.logger.info("Erfolgreich verbunden mit Oracle-Datenbank")
            return True
        
        except Exception as e:
            self.logger.error(f"Fehler beim Verbinden: {e}")
            return False
    
    def disconnect(self):
        """Trennt Verbindung zur Datenbank"""
        if self.connection:
            try:
                self.connection.close()
                self.logger.info("Datenbankverbindung geschlossen")
            except Exception as e:
                self.logger.error(f"Fehler beim Schließen der Verbindung: {e}")
    
    def execute_query(self, query: str, params: List = None) -> bool:
        """Führt eine Abfrage aus"""
        try:
            cursor = self.connection.cursor()
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            cursor.close()
            return True
        except Exception as e:
            self.logger.error(f"Fehler bei Query-Ausführung: {e}")
            return False
    
    def table_exists(self, table_name: str) -> bool:
        """Prüft, ob eine Tabelle existiert"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"SELECT 1 FROM {table_name} WHERE 1=0")
            cursor.close()
            return True
        except:
            return False
    
    def count_rows(self, table_name: str) -> int:
        """Zählt die Datensätze in einer Tabelle"""
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            result = cursor.fetchone()
            cursor.close()
            return result[0] if result else 0
        except Exception as e:
            self.logger.error(f"Fehler beim Zählen: {e}")
            return -1
    
    def commit(self):
        """Committet die Änderungen"""
        if self.connection:
            self.connection.commit()


# ============================================================================
# KONFIGURATION LADEN
# ============================================================================

class ConfigurationLoader:
    """Lädt und validiert die YAML-Konfiguration"""
    
    def __init__(self, config_file_path: str, logger: logging.Logger):
        self.config_file_path = config_file_path
        self.logger = logger
        self.config = None
    
    def load(self) -> Dict:
        """Lädt die Konfigurationsdatei"""
        try:
            with open(self.config_file_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f)
            
            self.logger.info(f"Konfiguration geladen: {self.config_file_path}")
            self._validate()
            return self.config
        
        except Exception as e:
            self.logger.error(f"Fehler beim Laden der Konfiguration: {e}")
            raise
    
    def _validate(self):
        """Validiert die Konfiguration"""
        if not self.config.get('database', {}).get('table_name'):
            raise ValueError("table_name muss in der Konfiguration definiert sein")
        
        if not self.config.get('columns'):
            raise ValueError("columns muss in der Konfiguration definiert sein")
        
        for col in self.config['columns']:
            if not col.get('csv_column') or not col.get('db_column'):
                raise ValueError("Jede Spalte muss csv_column und db_column haben")


# ============================================================================
# CSV DATEN-VERARBEITUNG
# ============================================================================

class CSVProcessor:
    """Verarbeitet die CSV-Datei"""
    
    def __init__(self, csv_file_path: str, logger: logging.Logger):
        self.csv_file_path = csv_file_path
        self.logger = logger
        self.df = None
    
    def load(self) -> pd.DataFrame:
        """Lädt die CSV-Datei"""
        try:
            self.df = pd.read_csv(self.csv_file_path)
            self.logger.info(f"CSV geladen: {len(self.df)} Zeilen, {len(self.df.columns)} Spalten")
            return self.df
        
        except Exception as e:
            self.logger.error(f"Fehler beim Laden der CSV: {e}")
            raise
    
    def validate(self, config: Dict) -> bool:
        """Validiert, dass alle notwendigen CSV-Spalten existieren"""
        csv_columns = set(self.df.columns)
        required_columns = set(col['csv_column'] for col in config['columns'])
        
        missing = required_columns - csv_columns
        if missing:
            self.logger.error(f"Fehlende CSV-Spalten: {missing}")
            return False
        
        return True
    
    def get_data_for_insert(self, config: Dict) -> List[Tuple]:
        """Bereitet Daten für INSERT vor"""
        rows = []
        
        for _, row in self.df.iterrows():
            values = []
            for col_mapping in config['columns']:
                csv_col = col_mapping['csv_column']
                value = row[csv_col]
                
                # Konvertierung je nach Datentyp
                if pd.isna(value):
                    values.append(None)
                elif 'date_format' in col_mapping:
                    try:
                        # Parse mit angegebenem Format und konvertiere zu String
                        date_obj = pd.to_datetime(value, format=col_mapping['date_format'])
                        values.append(date_obj)
                    except Exception as e:
                        self.logger.warning(f"Fehler beim Datums-Parse: {e}, verwende Original-Wert")
                        values.append(value)
                else:
                    # Konvertiere zu String wenn nicht None
                    values.append(str(value) if value is not None else None)
            
            rows.append(tuple(values))
        
        return rows


# ============================================================================
# IMPORT-STRATEGIEN
# ============================================================================

class ImportStrategy:
    """Basis-Klasse für Import-Strategien"""
    
    def __init__(self, db: OracleDatabase, logger: logging.Logger):
        self.db = db
        self.logger = logger
    
    def execute(self, table_name: str, columns: List[Dict], rows: List[Tuple]) -> int:
        """Führt den Import aus. Gibt Anzahl eingefügter Zeilen zurück."""
        raise NotImplementedError


class DeleteInsertStrategy(ImportStrategy):
    """DELETE_INSERT: Löscht bestehende Daten und importiert neu"""
    
    def execute(self, table_name: str, columns: List[Dict], rows: List[Tuple]) -> int:
        self.logger.info(f"Starten DELETE_INSERT Modus")
        
        # Lösche alle Daten
        self.logger.info(f"Lösche alle Daten aus {table_name}...")
        try:
            self.db.execute_query(f"DELETE FROM {table_name}")
            self.db.commit()
            self.logger.info("Daten gelöscht")
        except Exception as e:
            self.logger.error(f"Fehler beim Löschen: {e}")
            return 0
        
        # Führe INSERT aus
        return self._insert_rows(table_name, columns, rows)
    
    def _insert_rows(self, table_name: str, columns: List[Dict], rows: List[Tuple]) -> int:
        """Fügt Zeilen in die Datenbank ein"""
        db_columns = [col['db_column'] for col in columns]
        placeholders = ', '.join([':' + str(i + 1) for i in range(len(db_columns))])
        query = f"INSERT INTO {table_name} ({', '.join(db_columns)}) VALUES ({placeholders})"
        
        inserted = 0
        try:
            cursor = self.db.connection.cursor()
            
            for i, row in enumerate(rows):
                try:
                    cursor.execute(query, row)
                    inserted += 1
                    
                    # Batch-Commit
                    if (i + 1) % self.db.config.batch_size == 0:
                        self.db.commit()
                        self.logger.info(f"{inserted} Zeilen eingefügt...")
                
                except Exception as e:
                    self.logger.warning(f"Fehler beim Einfügen von Zeile {i + 1}: {e}")
            
            self.db.commit()
            cursor.close()
        
        except Exception as e:
            self.logger.error(f"Fehler bei Batch-Insert: {e}")
        
        self.logger.info(f"Insgesamt {inserted} Zeilen eingefügt")
        return inserted


class InsertOnlyStrategy(ImportStrategy):
    """INSERT_ONLY: Fügt nur neue Datensätze hinzu"""
    
    def execute(self, table_name: str, columns: List[Dict], rows: List[Tuple]) -> int:
        self.logger.info(f"Starten INSERT_ONLY Modus")
        
        return self._insert_rows(table_name, columns, rows)
    
    def _insert_rows(self, table_name: str, columns: List[Dict], rows: List[Tuple]) -> int:
        """Fügt Zeilen in die Datenbank ein"""
        db_columns = [col['db_column'] for col in columns]
        placeholders = ', '.join([':' + str(i + 1) for i in range(len(db_columns))])
        query = f"INSERT INTO {table_name} ({', '.join(db_columns)}) VALUES ({placeholders})"
        
        inserted = 0
        try:
            cursor = self.db.connection.cursor()
            
            for i, row in enumerate(rows):
                try:
                    cursor.execute(query, row)
                    inserted += 1
                    
                    # Batch-Commit
                    if (i + 1) % self.db.config.batch_size == 0:
                        self.db.commit()
                        self.logger.info(f"{inserted} Zeilen eingefügt...")
                
                except Exception as e:
                    self.logger.warning(f"Fehler beim Einfügen von Zeile {i + 1}: {e}")
            
            self.db.commit()
            cursor.close()
        
        except Exception as e:
            self.logger.error(f"Fehler bei Batch-Insert: {e}")
        
        self.logger.info(f"Insgesamt {inserted} Zeilen eingefügt")
        return inserted


class UpsertStrategy(ImportStrategy):
    """UPSERT: Ersetzt Datensätze basierend auf unique_key"""
    
    def execute(self, table_name: str, columns: List[Dict], rows: List[Tuple], 
                config: Dict) -> int:
        self.logger.info(f"Starten UPSERT Modus")
        
        # Prüfe ob unique_key definiert ist
        unique_key = config.get('unique_key')
        if not unique_key:
            self.logger.error("unique_key muss für UPSERT definiert sein")
            return 0
        
        return self._upsert_rows(table_name, columns, rows, unique_key, config)
    
    def _upsert_rows(self, table_name: str, columns: List[Dict], rows: List[Tuple],
                     unique_key: str, config: Dict) -> int:
        """Führt UPSERT aus (Delete + Insert basierend auf unique_key)"""
        
        # Bestimme welche Spalten zum Update verwendet werden
        upsert_columns = config.get('upsert_columns', [])
        if not upsert_columns:
            # Wenn leer: alle Spalten außer unique_key
            upsert_columns = [col['db_column'] for col in columns 
                             if col['db_column'] != unique_key]
        
        # Finde die Index der unique_key-Spalte
        unique_key_index = None
        for i, col in enumerate(columns):
            if col['db_column'] == unique_key:
                unique_key_index = i
                break
        
        if unique_key_index is None:
            self.logger.error(f"unique_key '{unique_key}' nicht in Spalten-Mapping gefunden")
            return 0
        
        upserted = 0
        try:
            cursor = self.db.connection.cursor()
            
            for i, row in enumerate(rows):
                try:
                    # Lösche alte Datensätze mit demselben unique_key
                    delete_query = f"DELETE FROM {table_name} WHERE {unique_key} = :1"
                    cursor.execute(delete_query, (row[unique_key_index],))
                    
                    # Füge neuen Datensatz ein
                    db_columns = [col['db_column'] for col in columns]
                    placeholders = ', '.join([':' + str(j + 1) for j in range(len(db_columns))])
                    insert_query = f"INSERT INTO {table_name} ({', '.join(db_columns)}) VALUES ({placeholders})"
                    cursor.execute(insert_query, row)
                    
                    upserted += 1
                    
                    # Batch-Commit
                    if (i + 1) % self.db.config.batch_size == 0:
                        self.db.commit()
                        self.logger.info(f"{upserted} Datensätze upsert...")
                
                except Exception as e:
                    self.logger.warning(f"Fehler beim Upsert von Zeile {i + 1}: {e}")
            
            self.db.commit()
            cursor.close()
        
        except Exception as e:
            self.logger.error(f"Fehler bei Batch-Upsert: {e}")
        
        self.logger.info(f"Insgesamt {upserted} Datensätze upsert")
        return upserted


# ============================================================================
# HAUPTPROGRAMM
# ============================================================================

class CSVImporter:
    """Hauptklasse für den CSV-Import"""
    
    def __init__(self, config: Config, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.db = OracleDatabase(config, logger)
        self.config_loader = ConfigurationLoader(config.config_file_path, logger)
        self.csv_processor = CSVProcessor(config.csv_file_path, logger)
    
    def run(self) -> bool:
        """Führt den kompletten Import aus"""
        try:
            # Starte Datenbankverbindung
            if not self.db.connect():
                return False
            
            # Lade Konfiguration
            config = self.config_loader.load()
            table_name = config['database']['table_name']
            
            # Prüfe ob Tabelle existiert
            if not self.db.table_exists(table_name):
                self.logger.error(f"Tabelle '{table_name}' existiert nicht")
                return False
            
            initial_count = self.db.count_rows(table_name)
            self.logger.info(f"Tabelle '{table_name}' hat {initial_count} Datensätze")
            
            # Lade CSV
            csv_data = self.csv_processor.load()
            
            # Validiere CSV
            if not self.csv_processor.validate(config):
                return False
            
            # Bereite Daten vor
            rows = self.csv_processor.get_data_for_insert(config)
            
            # Führe Import aus
            result = self._execute_import(
                table_name,
                config['columns'],
                rows,
                config
            )
            
            # Zeige Ergebnis
            final_count = self.db.count_rows(table_name)
            self.logger.info(f"Import abgeschlossen: {result} Zeilen verarbeitet")
            self.logger.info(f"Tabelle hat nun {final_count} Datensätze (vorher: {initial_count})")
            
            return True
        
        except Exception as e:
            self.logger.error(f"Fehler beim Import: {e}", exc_info=True)
            return False
        
        finally:
            self.db.disconnect()
    
    def _execute_import(self, table_name: str, columns: List[Dict], 
                       rows: List[Tuple], config: Dict) -> int:
        """Wählt die richtige Strategie und führt Import aus"""
        
        if self.config.import_mode == 'DELETE_INSERT':
            strategy = DeleteInsertStrategy(self.db, self.logger)
            return strategy.execute(table_name, columns, rows)
        
        elif self.config.import_mode == 'INSERT_ONLY':
            strategy = InsertOnlyStrategy(self.db, self.logger)
            return strategy.execute(table_name, columns, rows)
        
        elif self.config.import_mode == 'UPSERT':
            strategy = UpsertStrategy(self.db, self.logger)
            return strategy.execute(table_name, columns, rows, config)


def main():
    """Einstiegspunkt"""
    try:
        config = Config()
        logger = setup_logging(config.debug)
        
        logger.info("=" * 80)
        logger.info("CSV to Oracle Database Importer")
        logger.info("=" * 80)
        logger.info(f"Modus: {config.import_mode}")
        logger.info(f"CSV: {config.csv_file_path}")
        logger.info(f"Konfig: {config.config_file_path}")
        logger.info(f"Datenbank: {config.oracle_host}:{config.oracle_port}/{config.oracle_service_name}")
        
        # Initialisiere Oracle Instant Client
        try:
            oracledb.init_oracle_client(lib_dir="/opt/oracle/instantclient")
            logger.info("Oracle Instant Client initialisiert")
        except Exception as e:
            logger.warning(f"Fehler bei Oracle Client Initialisierung: {e}")
        
        importer = CSVImporter(config, logger)
        success = importer.run()
        
        if success:
            logger.info("✓ Import erfolgreich abgeschlossen")
            return 0
        else:
            logger.error("✗ Import fehlgeschlagen")
            return 1
    
    except Exception as e:
        print(f"Kritischer Fehler: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
