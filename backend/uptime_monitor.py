import psutil
from datetime import datetime, timezone


def get_uptime_info():
    boot_time = psutil.boot_time()
    current_time = datetime.now(timezone.utc)

    boot_datetime = datetime.fromtimestamp(
        boot_time,
        tz=timezone.utc
    )

    uptime = current_time - boot_datetime

    return {
        "boot_time": boot_datetime.isoformat(),
        "uptime_seconds": int(uptime.total_seconds()),
        "uptime": str(uptime).split(".")[0]
    }


def main():
    print(get_uptime_info())


if __name__ == "__main__":
    main()