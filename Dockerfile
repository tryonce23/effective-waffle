FROM python:3.11-slim

WORKDIR /app

# Installiere System-Dependencies für Oracle
RUN apt-get update && apt-get install -y --no-install-recommends \
    libaio1 \
    && rm -rf /var/lib/apt/lists/*

# Kopiere Requirements
COPY requirements.txt .

# Installiere Python Dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Kopiere Application
COPY main.py .
COPY config.yaml .

# Erstelle Verzeichnis für CSV-Daten
RUN mkdir -p /app/data

# Setze Umgebungsvariablen (können mit -e überschrieben werden)
ENV IMPORT_MODE=INSERT_ONLY
ENV DEBUG=false
ENV BATCH_SIZE=1000

# Starte das Script
CMD ["python", "main.py"]
