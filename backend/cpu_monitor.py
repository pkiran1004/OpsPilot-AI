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

def get_cpu_recommendation(health_status):
    if health_status == "CRITICAL":
        return "CInvestigate high CPU-consuming processes"
    elif health_status == "WARNING":
        return "Investigate resource utilization"
    else:
        return "Your CPU is performing well."
    
def main():
    information = get_cpu_info()

    print("=" * 60)
    print("OPSPILOT AI - CPU MONITORING")
    print("=" * 60)

    for key, value in information.items():
        print(f"{key.replace('_', ' ').title()}: {value}")

    recommendation = get_cpu_recommendation(information["health_status"])
    print(f"Recommendation: {recommendation}")

    print("=" * 60)


if __name__ == "__main__":
    main()