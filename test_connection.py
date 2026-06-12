#!/usr/bin/env python3
"""
Test-Skript zur Überprüfung der Oracle-Datenbankverbindung
Führt eine einfache Test-Query aus, um zu überprüfen, ob die Verbindung funktioniert
"""

import os
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    import oracledb
except ImportError as e:
    print(f"Fehler: {e}")
    print("Bitte installieren Sie die Dependencies: pip install -r requirements.txt")
    sys.exit(1)


def test_connection():
    """Testet die Datenbankverbindung"""
    
    # Lade .env falls vorhanden
    if Path('.env').exists():
        load_dotenv('.env')
    
    # Initialisiere Oracle Instant Client
    try:
        oracledb.init_oracle_client(lib_dir="/opt/oracle/instantclient")
        print("✓ Oracle Instant Client initialisiert")
    except Exception as e:
        print(f"⚠️  Fehler bei Oracle Client Initialisierung: {e}")
    
    # Lese Konfiguration
    user = os.getenv('ORACLE_USER', '').strip()
    password = os.getenv('ORACLE_PASSWORD', '').strip()
    host = os.getenv('ORACLE_HOST', 'localhost')
    port = int(os.getenv('ORACLE_PORT', '1521'))
    service = os.getenv('ORACLE_SERVICE_NAME', 'ORCL')
    
    # Validiere
    if not user or not password:
        print("❌ Fehler: ORACLE_USER und ORACLE_PASSWORD müssen gesetzt sein")
        print("   Bitte .env Datei mit Zugangsdaten erstellen oder Umgebungsvariablen setzen")
        return False
    
    print("🔍 Teste Oracle-Datenbankverbindung...")
    print(f"   Host: {host}:{port}")
    print(f"   Service: {service}")
    print(f"   User: {user}")
    
    try:
        dsn = oracledb.makedsn(host, port, service_name=service)
        
        print("📡 Verbinde...")
        connection = oracledb.connect(user=user, password=password, dsn=dsn)
        
        print("✅ Verbindung erfolgreich!")
        
        # Führe Test-Query aus
        cursor = connection.cursor()
        cursor.execute("SELECT SYSDATE FROM DUAL")
        result = cursor.fetchone()
        cursor.close()
        
        print(f"⏰ Oracle Systemzeit: {result[0]}")
        
        # Zeige verfügbare Tabellen
        cursor = connection.cursor()
        cursor.execute("""
            SELECT table_name 
            FROM user_tables 
            ORDER BY table_name
        """)
        tables = cursor.fetchall()
        cursor.close()
        
        if tables:
            print(f"\n📋 Verfügbare Tabellen ({len(tables)}):")
            for table in tables[:10]:  # Zeige maximal 10
                print(f"   - {table[0]}")
            if len(tables) > 10:
                print(f"   ... und {len(tables) - 10} weitere")
        else:
            print("\n⚠️  Keine Tabellen gefunden")
        
        connection.close()
        return True
    
    except oracledb.DatabaseError as e:
        print(f"❌ Datenbank-Fehler: {e}")
        return False
    except Exception as e:
        print(f"❌ Fehler: {e}")
        return False


if __name__ == '__main__':
    success = test_connection()
    sys.exit(0 if success else 1)
