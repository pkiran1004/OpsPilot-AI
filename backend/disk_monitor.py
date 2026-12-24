import psutil


def bytes_to_gb(value):
    return round(value / (1024 ** 3), 2)


def get_disk_health(usage):
    if usage >= 90:
        return "CRITICAL"
    elif usage >= 80:
        return "WARNING"
    return "NORMAL"


def get_disk_info():
    disks = []

    for partition in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(partition.mountpoint)

            disks.append({
                "device": partition.device,
                "mountpoint": partition.mountpoint,
                "filesystem": partition.fstype,
                "total_gb": bytes_to_gb(usage.total),
                "used_gb": bytes_to_gb(usage.used),
                "free_gb": bytes_to_gb(usage.free),
                "usage_percent": usage.percent,
                "health_status": get_disk_health(usage.percent)
            })

        except OSError:
            disks.append({
                "device": partition.device,
                "mountpoint": partition.mountpoint,
                "health_status": "UNKNOWN"
            })

    return disks


def main():
    for disk in get_disk_info():
        print(disk)


if __name__ == "__main__":
    main()