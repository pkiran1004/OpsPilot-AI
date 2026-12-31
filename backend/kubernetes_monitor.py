import json
import os

from kubernetes import client, config

RECOMMENDATIONS = {
    "CrashLoopBackOff":
        "Check container logs, application configuration and startup failures.",

    "ImagePullBackOff":
        "Verify image name, tag, registry access and image pull credentials.",

    "ErrImagePull":
        "Investigate image availability and registry connectivity.",

    "ErrImageNeverPull":
        "Verify that the required image is available on the node.",

    "OOMKilled":
        "Investigate memory usage, memory limits and possible memory leaks.",

    "CreateContainerConfigError":
        "Check referenced ConfigMaps, Secrets and container configuration.",

    "PodNotReady":
        "Check readiness probes, scheduling and application startup.",

    "PodFailed":
        "Inspect pod events and container termination details."
}


def classify_pod(phase, ready, containers):

    findings = []

    critical_reasons = {
        "CrashLoopBackOff",
        "ImagePullBackOff",
        "ErrImagePull",
        "ErrImageNeverPull",
        "OOMKilled",
        "CreateContainerConfigError",
        "CreateContainerError",
        "RunContainerError"
    }

    for container in containers:

        reason = container.get("reason")
        previous_reason = container.get("last_reason")

        if reason in critical_reasons:

            findings.append({
                "container": container["name"],
                "severity": "CRITICAL",
                "reason": reason,
                "recommendation": RECOMMENDATIONS.get(
                    reason,
                    "Investigate container events and configuration."
                )
            })

        elif container.get("exit_code") not in (None, 0):

            findings.append({
                "container": container["name"],
                "severity": "CRITICAL",
                "reason": reason or "ContainerError",
                "recommendation":
                    "Investigate the container exit code and logs."
            })

        elif previous_reason == "OOMKilled":

            findings.append({
                "container": container["name"],
                "severity": "WARNING",
                "reason": "PreviousOOMKilled",
                "recommendation":
                    "Review the previous memory-related termination."
            })

    if phase == "Failed" and not any(f["severity"] == "CRITICAL" for f in findings):

        findings.append({
            "severity": "CRITICAL",
            "reason": "PodFailed",
            "recommendation": RECOMMENDATIONS["PodFailed"]
        })

    elif phase != "Succeeded" and not ready and not findings:

        findings.append({
            "severity": "WARNING",
            "reason": "PodNotReady",
            "recommendation": RECOMMENDATIONS["PodNotReady"]
        })

    severities = [
        finding["severity"] for finding in findings
    ]

    if "CRITICAL" in severities:
        health = "CRITICAL"

    elif "WARNING" in severities:
        health = "WARNING"

    else:
        health = "NORMAL"

    return {
        "health_status": health,
        "findings": findings
    }


def summarize_pod(pod):

    containers = []

    conditions = pod.status.conditions or []

    ready = any(
        condition.type == "Ready"
        and condition.status == "True"
        for condition in conditions
    )

    container_statuses = (
        (pod.status.init_container_statuses or [])
        + (pod.status.container_statuses or [])
    )

    for container in container_statuses:

        state = container.state
        reason = None
        exit_code = None

        if state and state.waiting:
            reason = state.waiting.reason

        elif state and state.terminated:
            reason = state.terminated.reason
            exit_code = state.terminated.exit_code

        previous = container.last_state

        previous_reason = (
            previous.terminated.reason
            if previous and previous.terminated
            else None
        )

        containers.append({
            "name": container.name,
            "ready": container.ready,
            "restart_count": container.restart_count,
            "reason": reason,
            "last_reason": previous_reason,
            "exit_code": exit_code
        })

    analysis = classify_pod(
        pod.status.phase,
        ready,
        containers
    )

    return {
        "name": pod.metadata.name,
        "namespace": pod.metadata.namespace,
        "phase": pod.status.phase,
        "node": pod.spec.node_name,
        "ready": ready,
        "containers": containers,
        **analysis
    }


def kube_mode():
    return os.getenv("OPSPILOT_KUBE_MODE", "disabled").strip().lower()


def get_kubernetes_report():

    mode = kube_mode()

    namespace = os.getenv(
        "OPSPILOT_KUBE_NAMESPACE", "opspilot"
    )

    configuration = client.Configuration()

    if mode == "incluster":

        config.load_incluster_config(
            client_configuration=configuration
        )

    elif mode == "local":

        kube_config = os.getenv(
            "OPSPILOT_KUBE_CONFIG_JSON", ""
        )

        context = os.getenv("OPSPILOT_KUBE_CONTEXT") or None
        if kube_config:
            parsed = json.loads(kube_config)
            if not isinstance(parsed, dict):
                raise ValueError("Kubernetes configuration must be an object")
            config.load_kube_config_from_dict(
                parsed,
                context=context,
                client_configuration=configuration,
                persist_config=False
            )
        else:
            config.load_kube_config(
                config_file=os.getenv("KUBECONFIG") or None,
                context=context,
                client_configuration=configuration,
                persist_config=False
            )

    else:

        raise RuntimeError(
            "Kubernetes integration is disabled"
        )

    with client.ApiClient(configuration) as api_client:

        core_api = client.CoreV1Api(api_client)
        apps_api = client.AppsV1Api(api_client)

        pod_list = core_api.list_namespaced_pod(
            namespace=namespace,
            limit=100,
            _request_timeout=(3, 10)
        )

        deployment_list = apps_api.list_namespaced_deployment(
            namespace=namespace,
            limit=100,
            _request_timeout=(3, 10)
        )

        event_list = core_api.list_namespaced_event(
            namespace=namespace,
            limit=100,
            _request_timeout=(3, 10)
        )

        pods = [
            summarize_pod(pod)
            for pod in pod_list.items
        ]

        deployments = []

        for deployment in deployment_list.items:

            desired = deployment.spec.replicas or 0
            ready = deployment.status.ready_replicas or 0
            available = deployment.status.available_replicas or 0

            deployments.append({
                "name": deployment.metadata.name,
                "desired_replicas": desired,
                "ready_replicas": ready,
                "available_replicas": available,
                "health_status": (
                    "NORMAL"
                    if ready == desired and available == desired
                    else "WARNING"
                )
            })

        events = []

        for event in event_list.items:

            events.append({
                "resource": getattr(
                    event.involved_object,
                    "name",
                    None
                ),
                "type": event.type,
                "reason": event.reason,
                "count": event.count
            })

        truncated = any(
            bool(getattr(result.metadata, "_continue", None))
            for result in [
                pod_list,
                deployment_list,
                event_list
            ]
        )

        return {
            "namespace": namespace,
            "truncated": truncated,
            "summary": {
                "total_pods": len(pods),
                "normal_pods": sum(
                    pod["health_status"] == "NORMAL"
                    for pod in pods
                ),
                "warning_pods": sum(
                    pod["health_status"] == "WARNING"
                    for pod in pods
                ),
                "critical_pods": sum(
                    pod["health_status"] == "CRITICAL"
                    for pod in pods
                ),
                "total_deployments": len(deployments)
            },
            "pods": pods,
            "deployments": deployments,
            "events": events
        }