import psutil


def bytes_to_gb(value):
    return round(value / (1024 ** 3), 2)


def get_memory_health(usage):
    if usage >= 90:
        return "CRITICAL"
    elif usage >= 80:
        return "WARNING"
    return "NORMAL"


def get_memory_info():
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()

    return {
        "total_ram_gb": bytes_to_gb(memory.total),
        "available_ram_gb": bytes_to_gb(memory.available),
        "used_ram_gb": bytes_to_gb(memory.used),
        "ram_usage_percent": memory.percent,
        "swap_total_gb": bytes_to_gb(swap.total),
        "swap_used_gb": bytes_to_gb(swap.used),
        "swap_usage_percent": swap.percent,
        "health_status": get_memory_health(memory.percent)
    }


def main():
    information = get_memory_info()

    for key, value in information.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()