# OpsPilot AI

**Local-first infrastructure diagnostics, incident response and AI-assisted DevOps troubleshooting.**

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-Container-2496ED?logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Read--only-326CE5?logo=kubernetes&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-EC2%20%7C%20CloudWatch-FF9900?logo=amazonwebservices&logoColor=white)

OpsPilot AI is a DevOps/SRE portfolio application that turns infrastructure observations into actionable investigation workflows. It combines operating-system telemetry, persistent diagnostic evidence, structured incident response, searchable runbooks, and optional local-model explanations in one authenticated React console.

The design prioritizes **evidence over speculation, explicit permissions, reproducible troubleshooting and local-first operation**. It does not execute AI-generated commands, change Kubernetes resources, or automatically remediate systems.

[Features](#features) · [Architecture](#architecture) · [Quick start](#quick-start) · [Integrations](#optional-integrations) · [API](#api-reference) · [Testing](#testing-and-quality) · [Security](#security-and-operational-boundaries)

## Features

| Module | What works | Requirements |
|---|---|---|
| Host overview | CPU, memory, disk, system identity, uptime, process memory, network counters and interface state; health findings and JSON export | Python host |
| Diagnostic history | Explicit snapshots, persistent records, timestamped CPU/memory/disk trends and export | SQLite by default; PostgreSQL optional |
| Incident management | Manual or diagnostic-driven incident creation, severity, controlled status transitions, named-actor timeline, root-cause and resolution evidence, RCA export | Operator or admin for writes |
| AI assistant | Evidence-based rule engine, keyword runbook retrieval, optional semantic retrieval and local Ollama explanation; graceful fallback | Offline rules by default |
| CI/CD failure analyzer | Eight signature categories: dependencies, tests, image pull, permissions, resource limits, connectivity, configuration and rollout; guidance and line numbers | Sanitized log input; no pipeline credentials |
| Runbook explorer | Search bundled CPU, memory, disk, Kubernetes and CI/CD troubleshooting guides | No additional service |
| Kubernetes | Namespace-scoped pod/deployment health, readiness, failure reasons and recommendations | In-cluster service account |
| AWS | EC2, CloudWatch CPU data, report export, optional operator-approved S3 archive | Demo mode or read-oriented IAM access; archive permission is separate |
| Authentication | JWT access tokens, Argon2 password hashing, admin/operator/viewer roles | Explicit local administrator setup |
| Deployment & quality | Docker multi-stage image, non-root container, Compose persistence, Kubernetes manifests, Alembic migrations, automated tests | Docker/Kubernetes as needed |

### Console views

The following screenshots are from the running React dashboard with **synthetic demo telemetry** and a sample CI/CD failure log, rather than personal or production infrastructure.

![Host overview with resource history, health assessment, processes and network](docs/screenshots/overview.jpg)

![Pipeline analyzer displaying matched failure categories and guidance](docs/screenshots/pipeline.jpg)

| Workspace | Operator workflow |
|---|---|
| **Overview** | Refresh current metrics, inspect findings, save snapshots, follow resource trends and inspect processes/network. |
| **Kubernetes / AWS Cloud** | Inspect workload or instance status; integration failure is reported instead of showing invented data. AWS demo is explicitly marked. |
| **AI Assistant / Runbooks** | Search runbooks and correlate guidance with current system or Kubernetes observations. |
| **Pipeline** | Paste a sanitized log, analyze signatures, locate matching lines and export findings. |
| **Incidents / History** | Create evidence-backed incidents, progress through the lifecycle and export RCA/snapshot data. |

## Architecture

```mermaid
flowchart LR
    U["Operator / Viewer / Admin"] --> UI["React + TypeScript console"]
    UI -->|"Bearer JWT · JSON"| API["FastAPI"]
    API --> AUTH["Authentication / RBAC"]
    API --> HOST["psutil collectors"]
    API --> OPS["Trends / Pipeline / Runbooks"]
    API --> INC["Incident service"]
    API --> AI["Rules + knowledge retrieval"]
    API --> K8S["Kubernetes adapter"]
    API --> AWS["AWS adapter"]
    HOST --> HEALTH["Health assessment"]
    HEALTH --> INC
    INC --> DB[("SQLite / PostgreSQL")]
    OPS --> DB
    AI --> KB["Bundled runbooks"]
    AI -. "Optional localhost/in-cluster" .-> LLM["Ollama · generation / embeddings"]
    K8S --> CLUSTER["Namespace · read-only RBAC"]
    AWS --> CLOUD["EC2 / CloudWatch"]
    AWS -. "Explicit operator archive" .-> S3["S3"]
```

### Incident investigation lifecycle

```mermaid
stateDiagram-v2
    [*] --> OPEN: Manual incident or diagnostic finding
    OPEN --> INVESTIGATING: Operator adds investigation note
    INVESTIGATING --> RESOLVED: Record root cause and resolution
    RESOLVED --> CLOSED: Add closure note
    CLOSED --> [*]
```

### Diagnostic and AI workflow

```mermaid
sequenceDiagram
    actor Operator
    participant UI as React console
    participant API as FastAPI
    participant Collector as Diagnostics / Kubernetes
    participant KB as Rule engine / runbooks
    participant DB as SQLite / PostgreSQL
    Operator->>UI: Refresh health / ask a question
    UI->>API: Authenticated request
    API->>Collector: Collect bounded evidence
    Collector-->>API: Observations and status
    API->>KB: Retrieve guidance
    KB-->>API: Evidence + possible causes
    API-->>UI: Report / analysis
    Operator->>UI: Save snapshot or create incident
    UI->>API: Explicit write request
    API->>DB: Persist evidence and timeline
    API-->>UI: Record confirmation
```

### Key design decisions

- **Separation of concerns:** collectors, API routers, persistence, AI adapters and UI are separate modules.
- **Failure awareness:** unavailable measurements remain unknown; missing numeric samples appear as gaps rather than zeros.
- **Local-first:** no external AI account is required for core diagnostics and rules. Optional integrations are explicit.
- **Human-in-the-loop:** incident resolution and S3 archiving are intentional operator actions; no automatic infrastructure changes.
- **Bounded data:** history queries are capped (100 records); pipeline input is capped (100,000 characters); analysis returns signatures, not raw log text.
- **Durable evidence:** saved snapshots and incident events are separate from live requests.

## Technology stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI, Pydantic, Uvicorn, psutil |
| Frontend | React, TypeScript, Vite, responsive CSS, SVG trend chart |
| Persistence | SQLAlchemy, SQLite, PostgreSQL, Alembic |
| Identity | JWT HS256, Argon2, role-based authorization |
| AI / AIOps | Deterministic rules, keyword runbooks, optional Ollama local LLM and embedding retrieval |
| Infrastructure | Docker, Docker Compose, Kubernetes manifests, AWS boto3 |
| Quality | pytest, TypeScript build, Oxlint, GitHub Actions quality checks |

## Quick start

### Prerequisites

- Python 3.12 or 3.13
- Node.js 24 and npm (for building the React dashboard)
- Git; optionally Docker Desktop / Docker Engine
- Free disk space for dependencies, local database and logs

No AWS account, Kubernetes cluster or LLM is required for the default local configuration.

### Windows (PowerShell)

```powershell
git clone https://github.com/pkiran1004/OpsPilot-AI.git
cd OpsPilot-AI
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

Copy-Item .env.example .env
$secret = python -c "import secrets; print(secrets.token_hex(32))"
(Get-Content .env) -replace '^OPSPILOT_JWT_SECRET=.*$', "OPSPILOT_JWT_SECRET=$secret" | Set-Content .env

python -m backend.create_admin

cd frontend/react-app
npm ci
npm run build
cd ../..

python -m uvicorn backend.api:app --host 127.0.0.1 --port 8005
```

If PowerShell policy prevents virtual-environment activation, use `.venv\Scripts\python.exe` in place of `python` throughout.

### Linux / macOS

```bash
git clone https://github.com/pkiran1004/OpsPilot-AI.git
cd OpsPilot-AI
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

cp .env.example .env
python - <<'PY'
from pathlib import Path
import secrets
p = Path(".env")
p.write_text(p.read_text().replace("OPSPILOT_JWT_SECRET=", "OPSPILOT_JWT_SECRET=" + secrets.token_hex(32), 1))
PY

python -m backend.create_admin
(cd frontend/react-app && npm ci && npm run build)
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8005
```

Administrator setup prompts for a username and a password of at least 12 characters. There are **no default production credentials**.

| URL | Purpose |
|---|---|
| [http://127.0.0.1:8005/ui/](http://127.0.0.1:8005/ui/) | React dashboard |
| [http://127.0.0.1:8005/docs](http://127.0.0.1:8005/docs) | Interactive API reference |
| [http://127.0.0.1:8005/health](http://127.0.0.1:8005/health) | API liveness |
| [http://127.0.0.1:8005/ready](http://127.0.0.1:8005/ready) | Database readiness |

If `/ui/` returns 404, run the frontend build from its directory and restart Uvicorn. The original HTML dashboard remains at `/dashboard`; use the React console for the new features.

### Docker Compose

Create `.env` with a strong JWT secret as above, then:

```bash
docker compose up -d --build
docker compose exec api python -m backend.create_admin
docker compose ps
docker compose logs -f api
```

Open **http://127.0.0.1:8001/ui/**. The database and reports use named volumes. Stop using `docker compose down`; avoid `down -v` unless you intentionally want to delete persisted data.

Container telemetry describes the environment visible to the container, not necessarily the underlying host or every cgroup-specific limit. For direct host measurements, run the Python backend on that host.

### Development mode

In terminal one, start FastAPI on port 8005 with `--reload`. In terminal two:

```bash
cd frontend/react-app
npm ci
npm run dev
```

Open http://127.0.0.1:5173/ui/. Vite proxies API calls to port 8005.

## Configuration

Copy [`.env.example`](.env.example) to `.env`. Keep real secrets outside Git.

| Variable | Default / accepted values | Description |
|---|---|---|
| `OPSPILOT_JWT_SECRET` | Required, at least 32 characters | Signing secret |
| `OPSPILOT_DB_PATH` | `data/opspilot.db` | Local SQLite location |
| `OPSPILOT_DATABASE_URL` | Empty | SQLAlchemy connection URL; e.g. PostgreSQL |
| `OPSPILOT_KUBE_MODE` | `disabled` / `incluster` | Enable cluster adapter |
| `OPSPILOT_KUBE_NAMESPACE` | `opspilot` | Namespace to inspect |
| `OPSPILOT_LLM_ENABLED` | `false` | Enable local LLM explanations |
| `OPSPILOT_OLLAMA_URL` | `http://127.0.0.1:11434` | Allowlisted local/cluster endpoint |
| `OPSPILOT_RAG_ENABLED` | `false` | Enable optional semantic retrieval |
| `OPSPILOT_AWS_MODE` | `disabled` / `demo` / `live` | AWS collection mode |
| `OPSPILOT_AWS_REGION` | `ap-south-1` | Region |
| `OPSPILOT_AWS_BUCKET`, `OPSPILOT_AWS_BUCKET_OWNER` | Empty | Explicit S3 archive destination and expected owner |
| `AWS_PROFILE` | Empty | Optional AWS CLI profile for local development |

Restart the backend after changing configuration. Compose passes its explicitly configured environment variables to the service; configure optional integration variables in Compose as needed.

## Optional integrations

### Local AI (Ollama)

Install Ollama separately, then pull the models you intend to use:

```bash
ollama pull qwen2.5:1.5b
ollama pull nomic-embed-text:v1.5
```

Set `OPSPILOT_LLM_ENABLED=true` and, for semantic retrieval, `OPSPILOT_RAG_ENABLED=true` in `.env`. Start Ollama before selecting **Local LLM** or **Semantic RAG** in the assistant. Rule-based troubleshooting works without either model. Model output is advisory and may be incorrect; verify retrieved guidance and live evidence before changing infrastructure.

### AWS

Set `OPSPILOT_AWS_MODE=demo` to explore the dashboard with explicitly synthetic EC2 data. For authorized resources, configure an AWS identity and region, then set mode to `live`. Use read-oriented EC2/CloudWatch access and scope S3 writes separately if archiving is required. See [IAM policy example](infrastructure/aws/iam-policy.json). AWS API and storage charges may apply.

### Kubernetes and PostgreSQL

The [Kubernetes manifests](infrastructure/kubernetes/) describe a namespaced deployment with read-only RBAC, PVCs, probes, non-root execution, PostgreSQL migrations and optional Ollama. They are lab templates, not a managed production deployment. Provision the namespace, required Secrets and storage, set your image/tag and cluster-specific configuration, and validate the manifests before applying. The deployment expects the image `opspilot-ai:1.0.0-aws` to be present locally (`imagePullPolicy: Never`).

For an independent PostgreSQL backend, set a protected URL such as `postgresql+psycopg://USER:PASSWORD@HOST/DB`, then run:

```bash
python -m alembic upgrade head
python -m backend.create_admin
```

Back up your data before changing storage engines or migrations. The default SQLite path initializes its schema automatically.

## API reference

All routes under `/api/v1/` require JWT authentication except login. Obtain a token via Swagger's **Authorize** dialog (OAuth2 password flow) or submit form-encoded credentials to the login route. Writes are role-gated as shown below.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health`, `/ready` | Public liveness/readiness |
| POST | `/api/v1/auth/login` | Issue access token |
| GET | `/api/v1/auth/me` | Current user |
| POST | `/api/v1/auth/register` | Admin-only account creation |
| GET | `/api/v1/diagnostics` | Composite host report |
| GET | `/api/v1/system`, `/cpu`, `/memory`, `/disk`, `/network`, `/processes`, `/uptime` | Individual collectors (all prefixed `/api/v1`) |
| POST / GET | `/api/v1/history` | Save (operator/admin) / list snapshots |
| GET | `/api/v1/history/{id}` | Snapshot detail |
| GET | `/api/v1/operations/trends?limit=30` | Saved metric samples, ordered oldest-first |
| GET | `/api/v1/operations/runbooks` | Local runbook catalog |
| POST | `/api/v1/operations/pipeline/analyze` | Analyze sanitized CI/CD logs |
| POST | `/api/v1/ai/chat` | Evidence-based assistant |
| POST / GET | `/api/v1/incidents/` | Create (operator/admin) / list incidents |
| POST | `/api/v1/incidents/from-diagnostics` | Create actionable incident (operator/admin) |
| GET | `/api/v1/incidents/{id}`, `/timeline`, `/rca` | Incident evidence |
| PATCH | `/api/v1/incidents/{id}/status` | Controlled transition (operator/admin) |
| GET | `/api/v1/kubernetes/report` | Namespace report |
| GET | `/api/v1/aws/report` | EC2 report |
| POST | `/api/v1/aws/reports` | Explicit S3 archive (operator/admin) |

The generated OpenAPI schema is authoritative for exact request and response models.

### Role matrix

| Capability | Viewer | Operator | Admin |
|---|:---:|:---:|:---:|
| View diagnostics, history, cloud/cluster and runbooks | Yes | Yes | Yes |
| Query assistant and analyze sanitized logs | Yes | Yes | Yes |
| Save snapshots, create and update incidents | No | Yes | Yes |
| Archive AWS report to configured S3 destination | No | Yes | Yes |
| Register new users | No | No | Yes |

## Example investigation

1. Open **Overview** and review CPU, RAM and disk measurements.
2. Save a snapshot. Save more at meaningful intervals to build a historical trend; these are **manual samples**, not a continuously scraped time series.
3. If a warning or critical finding appears, create a diagnostic-driven incident, or manually create an incident for a simulated failure.
4. Use the AI assistant with the **System diagnostics** source, then inspect evidence and runbooks.
5. In **Pipeline**, load the example log or paste sanitized CI output. Analyze known signatures and inspect the original matching lines.
6. Move the incident to **INVESTIGATING**, verify hypotheses, record root cause and resolution, and close it only after validation. Export the RCA report.

### Health thresholds

| Resource | Normal | Warning | Critical |
|---|---|---|---|
| CPU | Below 70% | 70–89.9% | 90% or above |
| Memory | Below 80% | 80–89.9% | 90% or above |
| Disk | Below 80% | 80–89.9% | 90% or above |

These are simple diagnostic thresholds, not SLOs or predictive alerts. A critical finding takes priority; unknown metrics remain unknown, and the assessment includes completeness.

## Repository layout

```text
OpsPilot-AI/
├── backend/
│   ├── api.py                 # Application, liveness, readiness
│   ├── auth.py                # JWT and role-enforced identity
│   ├── *_monitor.py           # Host and integration collectors
│   ├── diagnostics.py         # Safe composite report
│   ├── health_analyzer.py     # Resource threshold assessment
│   ├── operations_api.py      # Trends, pipeline analysis, runbooks
│   ├── ai_engine.py           # Evidence-based rules
│   ├── llm_provider.py        # Optional local model
│   ├── rag_engine.py          # Optional semantic retrieval
│   ├── incident_api.py        # Incident endpoints
│   ├── incident_service.py    # Lifecycle and RCA
│   ├── history.py             # Diagnostic persistence
│   └── models.py              # Database models
├── frontend/
│   ├── dashboard.html         # Legacy UI
│   └── react-app/             # Main responsive console
├── infrastructure/
│   ├── aws/                   # IAM policy example
│   └── kubernetes/            # Deployment, RBAC, persistence, labs
├── migrations/                # Alembic schema migrations
├── tests/                     # Backend automated tests
├── .github/workflows/         # CI quality gates
├── Dockerfile                 # Multi-stage non-root image
├── docker-compose.yml         # Local container deployment
├── .env.example               # Configuration template
└── requirements.txt           # Python dependencies
```

## Testing and quality

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m compileall -q backend tests

cd frontend/react-app
npm ci
npm run lint
npm run build
```

The automated suite covers authentication and role boundaries, host health, persistence, incidents, Kubernetes classification, AWS demo behavior, local AI fallback, retrieval and operations intelligence. Tests use local/test environments and mocks where appropriate; a successful suite does not imply live AWS, Kubernetes or Ollama connectivity.

CI runs backend and frontend checks independently on pushes and pull requests. Reproduce these commands locally before opening a change.

## Security and operational boundaries

- Do not commit `.env`, DB files, JWT secrets, access tokens, incident logs, cloud credentials or confidential infrastructure information.
- Administrators should generate a unique random signing secret and use unique passwords. Access tokens expire after 30 minutes; password hashes are stored instead of plaintext.
- Bind the local server to loopback. Any shared deployment additionally needs TLS, hardened ingress, rate limits, monitoring, centralized identity/secret management, backups and security review.
- Diagnostic reports can contain private host/process/network information. Treat saved reports and exports as sensitive.
- Pipeline logs are analyzed in memory and the API returns only matched categories, line numbers and guidance. Sanitization is still required before submission; reverse proxies and external logging layers must be configured not to capture request bodies.
- Kubernetes integration is read-only within a namespace; AWS live monitoring uses configured IAM permissions; S3 archive is an explicit privileged request.
- The optional local LLM produces advice, not executable automation. No infrastructure changes are executed from its answer.
- This is a portfolio/lab project. High availability, distributed collection, automated remediation, SLOs and production-grade multi-tenant isolation are not implemented.

## Troubleshooting

| Symptoms | Action |
|---|---|
| Login returns 503 | Configure `OPSPILOT_JWT_SECRET` with at least 32 characters, restart backend |
| Login returns 401 | Check the administrator exists, re-enter credentials, or sign in after token expiry |
| UI not found | Build frontend using `npm ci && npm run build`, restart API |
| Vite cannot reach API | Confirm FastAPI is running on `127.0.0.1:8005` |
| Trend view is empty | Save one or more snapshots using an operator/admin account |
| Kubernetes unavailable | Enable in-cluster mode and verify service account/RBAC/namespace |
| AWS unavailable | Use demo mode or validate the authorized live identity and region |
| LLM unavailable | Start the allowed Ollama endpoint and pull the configured model; rules still work |
| Database readiness fails | Check DB path permissions or PostgreSQL URL/migrations |

## Roadmap

- Configurable background sampling and retention policy
- Prometheus-compatible metrics and Grafana integration
- Deployment and change correlation, notification adapters and SLO reporting
- Additional sanitized CI/CD signatures and structured build integrations
- Integration tests against a disposable Kubernetes cluster and AWS sandbox
- Production hardening: external identity, TLS, rate limiting and supply-chain scanning

These are future enhancements, not claims of current functionality.

## Portfolio value

This project demonstrates practical DevOps/SRE engineering across Linux/system monitoring, REST APIs, incident lifecycle and RCA, resource troubleshooting, CI/CD analysis, containerization, Kubernetes RBAC, cloud observability, databases and local AI-assisted investigation.

For a resume, describe the features you personally implement, operate and can explain. Avoid unmeasured performance or availability claims.

**Project:** [pkiran1004/OpsPilot-AI](https://github.com/pkiran1004/OpsPilot-AI)
