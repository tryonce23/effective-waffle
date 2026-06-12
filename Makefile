.PHONY: help install build test run run-delete run-upsert clean logs docker-build docker-run

help:
	@echo "CSV to Oracle Database Importer - Makefile"
	@echo ""
	@echo "Verfügbare Befehle:"
	@echo "  make install        - Installiere Python Dependencies lokal"
	@echo "  make test           - Teste Datenbankverbindung"
	@echo "  make run            - Starte Import (INSERT_ONLY)"
	@echo "  make run-delete     - Starte Import mit DELETE_INSERT"
	@echo "  make run-upsert     - Starte Import mit UPSERT"
	@echo "  make docker-build   - Erstelle Docker-Image"
	@echo "  make docker-run     - Starte Docker-Container"
	@echo "  make logs           - Zeige letzten Log-Einträge"
	@echo "  make clean          - Lösche Logs und Cache"
	@echo ""

install:
	pip install -r requirements.txt

test:
	python test_connection.py

run:
	IMPORT_MODE=INSERT_ONLY python main.py

run-delete:
	IMPORT_MODE=DELETE_INSERT python main.py

run-upsert:
	IMPORT_MODE=UPSERT python main.py

docker-build:
	docker build -t csv-oracle-importer .

docker-run:
	docker run --env-file .env \
		-v $$(pwd)/data:/app/data \
		-v $$(pwd)/config.yaml:/app/config.yaml \
		csv-oracle-importer

docker-compose-up:
	docker-compose up

docker-compose-build:
	docker-compose build

logs:
	tail -f csv_import.log

clean:
	rm -f csv_import.log
	rm -rf __pycache__
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

setup:
	cp .env.example .env
	@echo "✅ .env erstellt. Bitte mit Ihren Datenbank-Zugangsdaten bearbeiten."
