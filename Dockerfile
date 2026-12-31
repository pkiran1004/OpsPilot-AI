FROM node:24-alpine AS frontend-build
WORKDIR /ui
COPY frontend/react-app/package*.json ./
RUN npm ci
COPY frontend/react-app/ ./
RUN npm run build

# The build stage has pip; the runtime image needs only installed application packages.
FROM python:3.13-slim AS python-deps
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv --without-pip /opt/venv \
    && python -m pip --python /opt/venv install --no-cache-dir -r /tmp/requirements.txt \
    && python -m pip --python /opt/venv check

FROM python:3.13-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Remove the base image's unused package managers and bundled ensurepip wheel.
# They are not used by OpsPilot and previously triggered fixable HIGH Trivy findings.
RUN python -m pip uninstall -y pip setuptools wheel \
    && rm -rf /usr/local/lib/python3.13/ensurepip \
    && groupadd --gid 10001 opspilot \
    && useradd --uid 10001 --gid 10001 --create-home opspilot \
    && mkdir -p /app/data /app/reports \
    && chown -R 10001:10001 /app

COPY --from=python-deps /opt/venv /opt/venv
COPY --chown=10001:10001 backend ./backend
COPY --from=frontend-build --chown=10001:10001 /ui/dist /app/frontend/react-app/dist
COPY --chown=10001:10001 alembic.ini /app/alembic.ini
COPY --chown=10001:10001 migrations/ /app/migrations/

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import urllib.request; assert urllib.request.urlopen('http://127.0.0.1:8000/ready', timeout=3).status == 200"]
CMD ["python", "-m", "uvicorn", "backend.api:app", "--host", "0.0.0.0", "--port", "8000"]
