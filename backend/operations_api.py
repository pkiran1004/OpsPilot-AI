"""Read-only operational insights. No shell execution or log persistence."""
import json
import math
import os
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.auth import get_current_user
from backend.aws_monitor import aws_mode
from backend.database import engine, get_db
from backend.history import get_history
from backend.kubernetes_monitor import kube_mode

router = APIRouter(
    prefix="/api/v1/operations",
    tags=["Operations intelligence"],
    dependencies=[Depends(get_current_user)],
)

# Match signatures, not arbitrary model-generated commands. Never return log lines.
SIGNATURES = [
    ("CI-001", "Dependency resolution", r"module not found|no matching distribution|cannot find module|eresolve|could not resolve dependencies", "Check dependency lockfiles, runtime versions and package registry availability."),
    ("CI-002", "Test failure", r"assertionerror|tests? failed|failed tests|test suite failed|\b[1-9]\d* failed\b", "Review the failing test and reproduce it against the same revision and environment."),
    ("CI-003", "Container image pull", r"imagepullbackoff|errimagepull|manifest unknown|pull access denied", "Confirm the image tag, registry access, and deployment image reference."),
    ("CI-004", "Access or permission", r"permission denied|accessdenied|403 forbidden|401 unauthorized|authentication required", "Verify the runner identity and least-privilege permissions; never print credentials."),
    ("CI-005", "Resource exhaustion", r"oomkilled|out of memory|no space left on device|exit code 137", "Inspect memory and disk usage, runner limits, and workload demand."),
    ("CI-006", "Connectivity", r"connection refused|connection timed out|could not resolve host|connection reset|tls handshake timeout", "Check DNS, network reachability, service health, and configured certificates."),
    ("CI-007", "Configuration or syntax", r"syntaxerror|invalid yaml|yaml: line|invalid configuration|validation failed", "Validate syntax and the expected configuration schema before retrying."),
    ("CI-008", "Deployment or rollout", r"progressdeadlineexceeded|rollout.{0,200}timed out|crashloopbackoff|deployment failed", "Inspect rollout status, pod events, readiness probes and recent changes."),
]


class LogRequest(BaseModel):
    log: str = Field(min_length=1, max_length=100_000)


def analyze_log(log: str) -> dict:
    lines = log.splitlines()
    findings = []
    for rule_id, category, pattern, guidance in SIGNATURES:
        regex = re.compile(pattern, re.IGNORECASE)
        matches = [index for index, line in enumerate(lines, 1) if regex.search(line)]
        if matches:
            findings.append({
                "id": rule_id, "category": category, "matches": len(matches),
                "line_numbers": matches[:20], "guidance": guidance,
            })
    return {
        "mode": "signature-based",
        "line_count": len(lines),
        "findings": findings,
        "summary": (
            f"{len(findings)} failure categories matched; verify against the original build."
            if findings else "No known failure signature matched. Inspect the build exit status and preceding context."
        ),
        "limitations": "Matches are hypotheses, not confirmed root causes. Logs are not returned, stored, or sent to an LLM.",
    }


@router.post("/pipeline/analyze")
def pipeline_analysis(request: LogRequest):
    if not request.log.strip():
        raise HTTPException(status_code=422, detail="Provide non-empty pipeline logs")
    return analyze_log(request.log)


def percentage(value):
    if isinstance(value, (float, int)) and not isinstance(value, bool):
        if math.isfinite(value) and 0 <= value <= 100:
            return round(value, 2)
    return None


def snapshot_point(record):
    report = record.report if isinstance(record.report, dict) else {}

    def successful_data(name):
        section = report.get(name)
        if not isinstance(section, dict) or section.get("status") == "FAILED":
            return None
        return section.get("data")

    cpu = successful_data("cpu")
    memory = successful_data("memory")
    disks = successful_data("disk")
    cpu = cpu if isinstance(cpu, dict) else {}
    memory = memory if isinstance(memory, dict) else {}
    disk_values = [
        percentage(item.get("usage_percent"))
        for item in (disks if isinstance(disks, list) else [])
        if isinstance(item, dict) and item.get("health_status") != "UNKNOWN"
    ]
    valid_disks = [value for value in disk_values if value is not None]
    return {
        "id": record.id, "timestamp": record.created_at,
        "health": record.overall_health,
        "cpu": percentage(cpu.get("cpu_usage_percent")),
        "memory": percentage(memory.get("ram_usage_percent")),
        "disk": max(valid_disks, default=None),
    }


@router.get("/trends")
def trends(limit: int = Query(30, ge=1, le=100), db: Session = Depends(get_db)):
    records = get_history(db, limit=limit)
    points = [snapshot_point(record) for record in reversed(records)]
    return {"source": "saved_snapshots", "points": points}


@router.get("/runbooks")
def runbooks():
    return json.loads(Path(__file__).with_name("knowledge_base.json").read_text(encoding="utf-8"))

@router.get("/integrations")
def integrations():
    """Configuration only; does not assert connectivity or disclose credentials."""
    aws = aws_mode()
    kube = kube_mode()
    return {
        "aws": aws if aws in {"disabled", "demo", "live"} else "invalid",
        "kubernetes": kube if kube in {"disabled", "local", "incluster"} else "invalid",
        "llm_enabled": os.getenv("OPSPILOT_LLM_ENABLED", "false").lower() == "true",
        "rag_enabled": os.getenv("OPSPILOT_RAG_ENABLED", "false").lower() == "true",
        "database": engine.dialect.name,
    }

@router.get("/service")
def service_metrics():
    """Process-lifetime counters from the same registry Prometheus scrapes."""
    from backend.metrics import registry
    rows = {}
    for metric in registry.collect():
        for sample in metric.samples:
            labels = sample.labels
            route = labels.get("route")
            if route is None:
                continue
            row = rows.setdefault(route, {"route": route, "requests": 0, "errors": 0, "duration_seconds": 0.0, "observations": 0})
            if sample.name == "opspilot_http_requests_total":
                row["requests"] += int(sample.value)
                if labels["status"].startswith("5"):
                    row["errors"] += int(sample.value)
            elif sample.name == "opspilot_http_request_duration_seconds_sum":
                row["duration_seconds"] = sample.value
            elif sample.name == "opspilot_http_request_duration_seconds_count":
                row["observations"] = int(sample.value)
    return {"scope": "current_api_process", "routes": sorted(rows.values(), key=lambda r: (-r["requests"], r["route"]))}
