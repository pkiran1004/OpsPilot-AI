FROM node:24-alpine AS frontend-build

WORKDIR /ui

COPY frontend/react-app/package*.json ./

RUN npm ci

COPY frontend/react-app/ ./

RUN npm run build
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

RUN groupadd --gid 10001 opspilot \
    && useradd --uid 10001 \
       --gid 10001 \
       --create-home opspilot \
    && mkdir -p /app/data /app/reports \
    && chown -R 10001:10001 /app

COPY --chown=10001:10001 backend ./backend

COPY --chown=10001:10001 frontend ./frontend

COPY --chown=10001:10001 tests ./tests

COPY --from=frontend-build --chown=10001:10001 \
    /ui/dist /app/frontend/react-app/dist

COPY --chown=10001:10001 alembic.ini /app/alembic.ini

COPY --chown=10001:10001 migrations/ /app/migrations/  

USER 10001:10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s \
    --start-period=15s --retries=3 \
    CMD ["python", "-c", "import urllib.request; assert urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status == 200"]

CMD ["python", "-m", "uvicorn", "backend.api:app", "--host", "0.0.0.0", "--port", "8000"]