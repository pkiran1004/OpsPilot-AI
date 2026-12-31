import json

from backend.config import PROJECT_NAME, PROJECT_VERSION
from backend.diagnostics import get_diagnostics
from backend.health_analyzer import analyze_health
from backend.report_generator import save_report


def main():
    print("=" * 60)
    print(f"{PROJECT_NAME.upper()} {PROJECT_VERSION}")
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