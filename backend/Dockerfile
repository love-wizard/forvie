FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WILDBOUND_DATA_DIR=/var/lib/wildbound

WORKDIR /app

COPY requirements.lock.txt /tmp/requirements.lock.txt
RUN python -m pip install --no-cache-dir --require-hashes -r /tmp/requirements.lock.txt \
    && rm /tmp/requirements.lock.txt \
    && groupadd --system --gid 10001 wildbound \
    && useradd --system --uid 10001 --gid wildbound --home-dir /nonexistent wildbound \
    && mkdir -p /var/lib/wildbound \
    && chown wildbound:wildbound /var/lib/wildbound

COPY --chown=wildbound:wildbound . /app/backend

USER wildbound
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"

CMD ["python", "-m", "uvicorn", "backend.wildbound_ai.server:create_runtime_app", \
     "--factory", "--host", "0.0.0.0", "--port", "8000"]
