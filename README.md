# OpsPilot AI

**Local-first infrastructure diagnostics, incident response and AI-assisted DevOps troubleshooting.**

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-Container-2496ED?logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Read--only-326CE5?logo=kubernetes&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-EC2%20%7C%20CloudWatch-FF9900?logo=amazonwebservices&logoColor=white)
[![OpsPilot CI](https://github.com/pkiran1004/OpsPilot-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/pkiran1004/OpsPilot-AI/actions/workflows/ci.yml)

OpsPilot AI is a DevOps/SRE portfolio application that turns infrastructure observations into actionable investigation workflows. It combines operating-system telemetry, persistent diagnostic evidence, structured incident response, searchable runbooks, and optional local-model explanations in one authenticated React console.

The design prioritizes **evidence over speculation, explicit permissions, reproducible troubleshooting and local-first operation**. It does not execute AI-generated commands, change Kubernetes resources, or automatically remediate systems.

**Start here:** [Setup.txt — full Windows, WSL, Docker, Kubernetes, AWS and CI/CD instructions](Setup.txt) · [Original learning roadmap](docs/learning-roadmap.md)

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
| Service reliability | API route requests, 5xx ratio, mean duration and database readiness; Prometheus scrape endpoint | No additional service |
| Observability | Provisioned Grafana dashboard, request rate, p95 latency, error ratio, scrape availability and alert rules | Optional Compose monitoring stack |
| Deployment & quality | Non-root Docker, Compose persistence, Kubernetes RBAC, PostgreSQL migrations, Ansible, Helm and manual Argo CD GitOps | Docker/Kubernetes as needed |
| Delivery & security | GitHub Actions and Jenkins pipeline, container smoke tests, Trivy gate; tagged GHCR package publishing | Trusted CI runner and registry access |

### Console views

The screenshots below were captured from the current compiled React console in a browser. Overview and mobile use explicitly synthetic example host/snapshot data; service telemetry shows a temporary test API process and the pipeline view shows a sample log. These are demonstrations, not production performance claims.

![Host overview with resource history, health assessment, processes and network](docs/screenshots/overview.jpg)

![Service reliability and API route telemetry](docs/screenshots/service-health.jpg)

![Pipeline analyzer displaying matched failure categories and guidance](docs/screenshots/pipeline.jpg)

<details>
<summary>Mobile console</summary>

<img src="docs/screenshots/mobile.jpg" alt="Responsive mobile view" width="390" />

</details>

| Workspace | Operator workflow |
|---|---|
| **Overview** | Refresh current metrics, inspect findings, save snapshots, follow resource trends and inspect processes/network. |
| **Service Health** | Inspect request counts, 5xx ratio, mean latency, readiness and export per-route telemetry. |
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
| Infrastructure | Docker, Docker Compose, Kubernetes, Helm, Argo CD, Terraform, Ansible, AWS boto3 |
| Observability | Prometheus metrics, Grafana provisioned dashboard and alert rules |
| Quality | pytest, TypeScript, Oxlint, GitHub Actions, Jenkins, Trivy, GHCR |

## Quick start

### Prerequisites

- Python 3.12 or 3.13
- Node.js 24 and npm (for building the React dashboard)
- Git; optionally Docker Desktop / Docker Engine
- Free disk space for dependencies, local database and logs

No AWS account, Kubernetes cluster or LLM is required for the default local configuration.

### Recommended Windows quick start (Docker)

For your existing clone, first review local changes with `git status` and run `git pull --ff-only origin main`. For a new clone:

```powershell
git clone https://github.com/pkiran1004/OpsPilot-AI.git
cd OpsPilot-AI
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
docker compose exec api python -m backend.create_admin
docker compose ps
```

Open **[http://127.0.0.1:8001/ui/](http://127.0.0.1:8001/ui/)**. The older `/dashboard` address redirects to `/ui/`. Choose a unique administrator password of at least 12 characters. If you already created an administrator, use that account. The setup script creates a random signing secret only if `.env` does not exist and preserves existing data. AWS demo is enabled in the fresh environment template; Kubernetes and local models are opt-in. To change the port, set `OPSPILOT_PORT` in `.env`.

### Native Windows development

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1 -Native
.\.venv\Scripts\python.exe -m backend.create_admin
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8005
```

Open [http://127.0.0.1:8005/ui/](http://127.0.0.1:8005/ui/). Native mode is recommended for direct host telemetry and AWS SSO.

For an offline terminal-only diagnostic report, run `python -m backend.main` after installing the native dependencies. It saves JSON under `reports/`.

### Linux / WSL / macOS

```bash
bash scripts/setup.sh            # Docker
# or
bash scripts/setup.sh --native
.venv/bin/python -m backend.create_admin
.venv/bin/python -m uvicorn backend.api:app --host 127.0.0.1 --port 8005
```

Docker uses `docker compose exec api python -m backend.create_admin`. SQLite and reports use named volumes in Compose. Stop with `docker compose down`; never use `down -v` unless you intend to delete data. Container telemetry describes the environment visible to the container, not necessarily underlying physical host utilization or cgroup limits.

| Route | Purpose |
|---|---|
| `/ui/` | Main React console |
| `/docs` | Interactive OpenAPI |
| `/health` | Liveness |
| `/ready` | Database readiness |
| `/metrics` | Internal Prometheus exposition |

For the full guided procedure, including your existing kind lab and PostgreSQL, use [Setup.txt](Setup.txt).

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
| `OPSPILOT_KUBE_MODE` | `disabled` / `incluster` / `local` | Enable cluster adapter |
| `OPSPILOT_KUBE_CONTEXT` | Empty | Optional context in trusted local kubeconfig |
| `OPSPILOT_KUBE_NAMESPACE` | `opspilot` | Namespace to inspect |
| `OPSPILOT_LLM_ENABLED` | `false` | Enable local LLM explanations |
| `OPSPILOT_OLLAMA_URL` | `http://127.0.0.1:11434` | Allowlisted local/cluster endpoint |
| `OPSPILOT_RAG_ENABLED` | `false` | Enable optional semantic retrieval |
| `OPSPILOT_AWS_MODE` | `disabled` / `demo` / `live` | AWS collection mode |
| `OPSPILOT_AWS_REGION` | `ap-south-1` | Region |
| `OPSPILOT_AWS_BUCKET`, `OPSPILOT_AWS_BUCKET_OWNER` | Empty | Explicit S3 archive destination and expected owner |
| `AWS_PROFILE` | Empty | Optional AWS CLI profile for local development |
| `OPSPILOT_PORT` | 8001 | Compose loopback host port |
| `GRAFANA_ADMIN_PASSWORD` | Required for monitoring stack | Unique Grafana administrator password |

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

## Delivery, infrastructure and observability

```mermaid
flowchart LR
    G["Git commit"] --> CI["GitHub Actions / Jenkins"]
    CI --> T["Tests · lint · infrastructure validation"]
    T --> IM["Build + smoke test"]
    IM --> S["Trivy gate"]
    S --> R["Tagged GHCR image"]
    R --> H["Helm values / reviewed Git change"]
    H --> A["Argo CD manual sync"]
    A --> K["Kubernetes"]
    P["Prometheus"] -->|"scrape /metrics"| K
    F["Grafana"] --> P
```

The diagram shows the intended delivery flow, not an automatically configured production deployment. The local Helm chart defaults to a kind-loaded image; publishing and registry access are optional.

| Component | Location | Operational workflow |
|---|---|---|
| Terraform | [infrastructure/terraform](infrastructure/terraform/) | Mock tests, secure S3/VPC and opt-in EC2; real AWS plan/apply only after authorization |
| Ansible | [infrastructure/ansible](infrastructure/ansible/) | Preflight → build → container → verification on WSL/Linux |
| GitHub Actions | [.github/workflows/ci.yml](.github/workflows/ci.yml) | Tests, build, Helm/Terraform/Ansible validation, smoke and Trivy gate |
| Jenkins | [Jenkinsfile](Jenkinsfile) | Trusted Linux build agent, parallel validation, image smoke and container scan |
| Release | [.github/workflows/release.yml](.github/workflows/release.yml) | Tag-only publication to GHCR; no automatic cloud deploy |
| Prometheus / Grafana | [compose.monitoring.yml](compose.monitoring.yml), [monitoring config](infrastructure/monitoring/) | 15s scrape, 7d retention, dashboard provisioning and two alert rules |
| Helm | [infrastructure/helm/opspilot](infrastructure/helm/opspilot/) | Single replica SQLite lab with PVC, probes, restricted RBAC and existing Secret |
| Argo CD | [infrastructure/gitops/application.yaml](infrastructure/gitops/application.yaml) | Manual reviewed sync in separate namespace; no automatic prune |

### Monitoring

Set a unique `GRAFANA_ADMIN_PASSWORD` in your untracked `.env`, then:

```bash
docker compose -f docker-compose.yml -f compose.monitoring.yml up -d --wait
```

Open [Prometheus targets](http://127.0.0.1:9090/targets) and [Grafana](http://127.0.0.1:3000/). Use Grafana's OpsPilot AI folder. Grafana charts are actual scraped API metrics, not snapshot history; the latter stays in the OpsPilot console. Alerts are evaluated locally (no Alertmanager notification delivery). Metrics contain route templates, not raw URL IDs, users, host details or request content. The in-app service page reports current process counters; restart resets them. Keep the unauthenticated `/metrics` endpoint internal and block public ingress access.

### Kubernetes with Helm / GitOps

The new Helm chart provides the simplest independent local cluster path. See [Setup.txt sections 5–6](Setup.txt) for creating Secrets outside Git, loading the image into kind, verifying namespace RBAC, and running the existing PostgreSQL deployment separately. The Argo CD example requires an installed Argo CD instance, a pre-created Secret and accessible image; manual synchronization is intentional. Helm does not provision PostgreSQL or Ollama; the existing raw manifests provide those optional lab components.

### CI security policy

Pull requests run read-only quality checks. The Docker image gate fails on fixable HIGH/CRITICAL findings from Trivy. Review unfixed and lower-severity findings separately; a passing gate is not certification. Release publication requires a version tag and GitHub Packages permission. Jenkins requires a dedicated trusted Docker-capable agent. No workflow applies Terraform, writes live AWS data, or deploys to a real cluster automatically.

## API reference

All routes under `/api/v1/` require JWT authentication except login. Obtain a token via Swagger's **Authorize** dialog (OAuth2 password flow) or submit form-encoded credentials to the login route. Writes are role-gated as shown below.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health`, `/ready` | Local liveness/readiness |
| GET | `/metrics` | Internal Prometheus metrics |
| GET | `/api/v1/operations/integrations` | Configuration modes (not connectivity claims) |
| GET | `/api/v1/operations/service` | Authenticated per-route process counters |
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
│   └── react-app/             # Single responsive console
├── infrastructure/
│   ├── aws/                   # IAM policy example
│   ├── kubernetes/            # Raw PostgreSQL deployment and labs
│   ├── terraform/             # Optional AWS IaC and mock tests
│   ├── ansible/               # Local deployment automation
│   ├── monitoring/            # Prometheus/Grafana provisioning
│   ├── helm/opspilot/         # Independent chart
│   └── gitops/                # Argo CD manual sync
├── scripts/                   # Windows and Linux setup
├── Setup.txt                  # Complete runbook
├── Jenkinsfile                # Jenkins pipeline
├── compose.monitoring.yml     # Optional monitoring stack
├── migrations/                # Alembic schema migrations
├── tests/                     # Isolated backend automated tests
├── docs/learning-roadmap.md   # Original step-by-step study plan
├── .github/workflows/         # CI quality gates
├── Dockerfile                 # Multi-stage non-root image
├── docker-compose.yml         # Local container deployment
├── .env.example               # Configuration template
├── requirements.txt           # Runtime dependency pins
└── requirements-dev.txt       # Runtime + test/lint dependencies
```

## Testing and quality

```bash
python -m pip install -r requirements-dev.txt
python -m pip check
python -m ruff check --isolated --select F backend tests migrations
python -m pytest -q
python -m compileall -q backend tests migrations

cd frontend/react-app
npm ci
npm run lint
npm run build
```

The automated suite covers authentication and role boundaries, host health, persistence, incidents, Kubernetes classification, AWS demo behavior, local AI fallback, retrieval and operations intelligence. Tests use local/test environments and mocks where appropriate; a successful suite does not imply live AWS, Kubernetes or Ollama connectivity.

CI runs backend, frontend and infrastructure checks on pushes and pull requests, followed by a container smoke test and security gate. The local test suite and build do not prove live cluster/cloud readiness. Tests automatically use a temporary SQLite database and disabled live integrations, even when a local .env specifies PostgreSQL or cloud access. The production image excludes tests, frontend source, pip, setuptools, bundled ensurepip and development tools. Run automated tests in the native development environment or CI.

**Validation of the repository audit:** 90 pytest tests passed; Python lint, dependency consistency, the production React build and frontend lint passed. A clean runtime-only virtual environment imported the API, Alembic and PostgreSQL driver without pip, pytest or setuptools; the Alembic migration completed against a disposable SQLite database. Workflow and infrastructure YAML parsed successfully. The current browser smoke test passed login, legacy URL redirection, snapshots, Service Health, AWS demo, disabled Kubernetes, Pipeline, AI rules, Runbooks refresh, mobile responsiveness and sign-out.

The preceding GitHub Actions run passed backend, frontend, Helm/Terraform/Ansible checks, and Docker smoke tests; its Trivy gate found five fixable HIGH findings in bundled Python tooling. The multi-stage runtime image has been slimmed to remove that unused tooling. The unchanged HIGH/CRITICAL gate must pass on the rebuilt image before a release is published. Follow [Actions](https://github.com/pkiran1004/OpsPilot-AI/actions) for the latest run.

Previous browser acceptance verified login, diagnostics, snapshots, Service Health, AWS demo, disabled Kubernetes, pipeline analysis, AI rules and mobile responsiveness. Live AWS, actual Kubernetes/Argo CD, Jenkins and Ollama still require your lab environment; no cloud resources were created.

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
- Deployment and change correlation, notification adapters and SLO reporting
- Additional sanitized CI/CD signatures and structured build integrations
- Integration tests against a disposable Kubernetes cluster and AWS sandbox
- Production hardening: external identity, TLS, rate limiting, SBOM/signing and deployment policy

These are future enhancements, not claims of current functionality.

## Portfolio value

This project demonstrates practical DevOps/SRE engineering across Linux/system monitoring, REST APIs, incident lifecycle and RCA, resource troubleshooting, CI/CD analysis, containerization, Kubernetes RBAC, cloud observability, databases and local AI-assisted investigation.

For a resume, describe the features you personally implement, operate and can explain. Avoid unmeasured performance or availability claims.

**Project:** [pkiran1004/OpsPilot-AI](https://github.com/pkiran1004/OpsPilot-AI)
