import psutil


def get_cpu_health(cpu_usage):
    if cpu_usage >= 90:
        return "CRITICAL"
    elif cpu_usage >= 70:
        return "WARNING"
    else:
        return "NORMAL"


def get_cpu_info():
    cpu_usage = psutil.cpu_percent(interval=1)

    cpu_info = {
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_processors": psutil.cpu_count(logical=True),
        "cpu_usage_percent": cpu_usage,
        "health_status": get_cpu_health(cpu_usage)
    }

    return cpu_info
