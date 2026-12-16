
from datetime import datetime, timezone

PROJECT_NAME = "OpsPilot AI"
PROJECT_VERSION = "1.0.0"


def get_health_status():
    return {
        "application": PROJECT_NAME,
        "version": PROJECT_VERSION,
        "status": "healthy",
        "mode": "offline",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


def main():
    health = get_health_status()

    print("=" * 50)
    print("Welcome to OpsPilot AI")
    print("=" * 50)

    for key, value in health.items():
        print(f"{key.capitalize()}: {value}")

    print("=" * 50)


if __name__ == "__main__":
    main()
