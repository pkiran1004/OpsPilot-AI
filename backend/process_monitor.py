import psutil


def get_process_info(limit=10):
    processes = []

    for process in psutil.process_iter(
        ["pid", "name", "memory_percent", "status"]
    ):
        try:
            info = process.info

            processes.append({
                "pid": info["pid"],
                "name": info["name"],
                "memory_percent": round(
                    info["memory_percent"] or 0, 2
                ),
                "status": info["status"]
            })

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            psutil.ZombieProcess
        ):
            continue

    processes.sort(
        key=lambda process: process["memory_percent"],
        reverse=True
    )

    return processes[:limit]


def main():
    for process in get_process_info():
        print(process)


if __name__ == "__main__":
    main()