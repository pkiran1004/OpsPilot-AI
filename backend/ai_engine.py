import json
import re
from datetime import datetime, timezone
from pathlib import Path

from kubernetes.client.exceptions import ApiException
from kubernetes.config.config_exception import ConfigException
from urllib3.exceptions import HTTPError

from backend.config import PROJECT_NAME, PROJECT_VERSION
from backend.cpu_monitor import get_cpu_info
from backend.diagnostics import safe_collect
from backend.disk_monitor import get_disk_info
from backend.kubernetes_monitor import get_kubernetes_report
from backend.memory_monitor import get_memory_info

KNOWLEDGE_FILE = (
    Path(__file__).resolve().parent
    / "knowledge_base.json"
)


def search_knowledge(question, limit=3):

    with KNOWLEDGE_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:
        knowledge = json.load(file)

    question = question.lower()
    matches = []

    for rule in knowledge:

        score = sum(
            bool(
                re.search(
                    r"(?<!\w)"
                    + re.escape(keyword.lower())
                    + r"(?!\w)",
                    question
                )
            )
            for keyword in rule["keywords"]
        )

        if score > 0:

            matches.append({
                **rule,
                "match_score": score
            })

    matches.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    return matches[:limit]


def resource_observation(
    name,
    data,
    metric,
    recommendation
):

    status = data.get(
        "health_status",
        "UNKNOWN"
    )

    if status == "NORMAL":
        recommendation = "Continue monitoring."

    elif status == "UNKNOWN":
        recommendation = "Collect additional diagnostic evidence."

    return {
        "resource": name,
        "usage_percent": data.get(metric),
        "status": status,
        "recommendation": recommendation
    }


def get_system_observations():

    observations = []

    cpu = safe_collect(get_cpu_info)
    memory = safe_collect(get_memory_info)
    disks = safe_collect(get_disk_info)

    observations.append(
        resource_observation(
            "CPU",
            cpu.get("data") or {},
            "cpu_usage_percent",
            "Investigate high CPU-consuming processes."
        )
    )

    observations.append(
        resource_observation(
            "Memory",
            memory.get("data") or {},
            "ram_usage_percent",
            "Investigate memory usage and possible exhaustion."
        )
    )

    disk_data = disks.get("data") or []

    if not disk_data:

        observations.append({
            "resource": "Disk",
            "usage_percent": None,
            "status": "UNKNOWN",
            "recommendation":
                "Disk diagnostic data is unavailable."
        })

    for disk in disk_data:

        observations.append(
            resource_observation(
                "Disk: " + str(
                    disk.get("mountpoint", "unknown")
                ),
                disk,
                "usage_percent",
                "Review filesystem utilization and storage growth."
            )
        )

    return observations


def get_cluster_observations():

    try:

        report = get_kubernetes_report()

    except (
        ApiException,
        ConfigException,
        RuntimeError,
        HTTPError,
        OSError,
        ValueError,
    ):

        return [{
            "resource": "Kubernetes",
            "status": "UNKNOWN",
            "recommendation":
                "Verify Kubernetes connectivity and RBAC."
        }]

    observations = []

    for pod in report["pods"]:

        for finding in pod["findings"]:

            observations.append({
                "resource": pod["name"],
                "status": finding["severity"],
                "reason": finding["reason"],
                "recommendation":
                    finding["recommendation"]
            })

        if not pod["findings"]:

            observations.append({
                "resource": pod["name"],
                "status": pod["health_status"],
                "reason": pod["phase"],
                "recommendation":
                    "Continue monitoring."
            })

    for deployment in report["deployments"]:

        observations.append({
            "resource": deployment["name"],
            "status": deployment["health_status"],
            "reason": (
                f'{deployment["ready_replicas"]}/'
                f'{deployment["desired_replicas"]} replicas ready'
            ),
            "recommendation": (
                "Continue monitoring."
                if deployment["health_status"] == "NORMAL"
                else "Review deployment rollout and pod events."
            )
        })

    if report["truncated"] or not observations:

        observations.append({
            "resource": "Kubernetes coverage",
            "status": "UNKNOWN",
            "recommendation":
                "The available report is incomplete or empty."
        })

    return observations


def get_overall_status(observations):

    statuses = [
        item["status"]
        for item in observations
    ]

    for status in [
        "CRITICAL",
        "WARNING",
        "UNKNOWN"
    ]:

        if status in statuses:
            return status

    return "NORMAL" if statuses else "UNKNOWN"


def ask_assistant(question, source="knowledge"):

    runbooks = search_knowledge(question)

    observations = []

    if source == "system":
        observations = get_system_observations()

    elif source == "kubernetes":
        observations = get_cluster_observations()

    elif source != "knowledge":
        raise ValueError("Unsupported diagnostic source")

    if source == "knowledge":

        status = "GUIDANCE"

        answer = (
            f"Found {len(runbooks)} relevant troubleshooting runbook(s)."
            if runbooks
            else "No matching runbook found. Provide more technical details."
        )

    else:

        status = get_overall_status(observations)

        answer = (
            f"Collected {len(observations)} observations "
            f"from {source}. Overall health: {status}."
        )

    return {
        "application": PROJECT_NAME,
        "version": PROJECT_VERSION,
        "mode": "offline-rule-based",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "source": source,
        "question": question,
        "answer": answer,
        "status": status,
        "observations": observations,
        "knowledge": runbooks,
        "assessment_complete": (
            None
            if source == "knowledge"
            else bool(observations) and all(
                item["status"] != "UNKNOWN"
                for item in observations
            )
        ),
        "limitations": (
            "Recommendations are hypotheses and require verification. "
            "No infrastructure changes have been performed."
        )
    }