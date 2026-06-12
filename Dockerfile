FROM python:3.11-slim

WORKDIR /app

# Installiere System-Dependencies für Oracle
RUN apt-get update && apt-get install -y --no-install-recommends \
    libaio1 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Oracle Instant Client wird zur Laufzeit bereitgestellt via Volume
# oder muss im Image installiert werden
# Beispiel für Instant Client Installation:
# RUN mkdir -p /opt/oracle && \
#     unzip -d /opt/oracle instantclient-basic-linux.x64-*.zip && \
#     echo /opt/oracle/instantclient_*/lib > /etc/ld.so.conf.d/oracle-instantclient.conf && \
#     ldconfig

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
