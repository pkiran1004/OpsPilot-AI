def analyze_health(report):
    findings = []
    incomplete = False

    for resource in ["cpu", "memory", "disk"]:
        section = report[resource]

        if section["status"] == "FAILED":
            incomplete = True

            findings.append({
                "resource": resource,
                "status": "UNKNOWN"
            })
            continue

        data = section["data"]
        items = data if isinstance(data, list) else [data]

        if not items:
            incomplete = True

        for item in items:
            status = item.get("health_status", "UNKNOWN")

            if status == "UNKNOWN":
                incomplete = True

            if status != "NORMAL":
                findings.append({
                    "resource": resource,
                    "device": item.get("device"),
                    "status": status
                })

    statuses = [item["status"] for item in findings]

    if "CRITICAL" in statuses:
        overall = "CRITICAL"
    elif "WARNING" in statuses:
        overall = "WARNING"
    elif incomplete:
        overall = "UNKNOWN"
    else:
        overall = "NORMAL"

    return {
        "overall_health": overall,
        "assessment_complete": not incomplete,
        "findings": findings
    }