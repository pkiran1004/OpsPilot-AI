import json
from datetime import datetime, timezone

from backend.diagnostics import get_diagnostics
from backend.health_analyzer import analyze_health
from backend.report_generator import save_report


PROJECT_NAME = "OpsPilot AI"
PROJECT_VERSION = "1.0.0"


def get_health_status():
    return {
        "application": PROJECT_NAME,
        "version": PROJECT_VERSION,
        "status": "running",
        "mode": "offline",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


def main():
    print("=" * 60)
    print("OPSPILOT AI 1.0.0")
    print("Infrastructure Diagnostic Platform")
    print("=" * 60)

    report = get_diagnostics()
    report["health_analysis"] = analyze_health(report)

    print(json.dumps(report, indent=4))

    report_path = save_report(report)

    print("=" * 60)
    print(f"Report saved: {report_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()