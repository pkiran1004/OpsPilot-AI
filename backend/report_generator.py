import json
from pathlib import Path
from datetime import datetime, timezone


def save_report(report):
    report_directory = Path("reports")
    report_directory.mkdir(exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    filepath = report_directory / (
        f"diagnostic_report_{timestamp}.json"
    )

    with filepath.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return str(filepath)