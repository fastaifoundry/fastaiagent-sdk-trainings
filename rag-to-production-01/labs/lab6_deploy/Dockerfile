# syntax=docker/dockerfile:1
# Lab 6 — the Refund Desk image. Build from the REPO ROOT (the image needs data/):
#   docker build -f labs/lab6_deploy/Dockerfile -t nimbus-refund-desk .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FASTEMBED_CACHE_PATH=/opt/fastembed

WORKDIR /app

# faiss needs the OpenMP runtime
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgomp1 \
 && rm -rf /var/lib/apt/lists/*

COPY labs/lab6_deploy/requirements-deploy.txt .
RUN pip install --no-cache-dir -r requirements-deploy.txt

# Same layout as the repo: desk.py finds data/ two folders up.
COPY data/ data/
COPY labs/lab6_deploy/*.py labs/lab6_deploy/

# Bake the embedding model AND the KB index into the image: a new container
# downloads nothing and indexes nothing, so it is ready in seconds.
RUN FASTAIAGENT_LOCAL_DB=/tmp/build.db python -c "import sys; sys.path.insert(0, 'labs/lab6_deploy'); \
from desk import load_kb; print(load_kb().status()['chunk_count'], 'chunks indexed')" \
 && rm -f /tmp/build.db*

# Run as a non-root user. All state goes to /data (mount a volume there).
RUN useradd --create-home --uid 10001 app \
 && mkdir -p /data \
 && chown -R app:app /app /data /opt/fastembed
USER app

ENV FASTAIAGENT_LOCAL_DB=/data/local.db \
    NIMBUS_LEDGER=/data/payouts.jsonl \
    FASTAIAGENT_TRACE_PAYLOADS=0 \
    PORT=8000
VOLUME /data
EXPOSE 8000

# Liveness for Docker. Orchestrators should route traffic on /readyz.
HEALTHCHECK --interval=15s --timeout=3s --start-period=30s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ['PORT'], timeout=2)"

CMD ["sh", "-c", "exec uvicorn --app-dir labs/lab6_deploy app:app --host 0.0.0.0 --port ${PORT}"]
