import platform
import socket


def get_system_info():
    system_info = {
        "hostname": socket.gethostname(),
        "operating_system": platform.system(),
        "os_release": platform.release(),
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "python_implementation": platform.python_implementation(),
        "node": platform.node(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "python_version": platform.python_version()
    }

    return system_info


def main():
    information = get_system_info()

    print("=" * 60)
    print("OPSPILOT AI - SYSTEM INFORMATION")
    print("=" * 60)

    for key, value in information.items():
        print(f"{key.replace('_', ' ').title()}: {value}")

    print("=" * 60)


if __name__ == "__main__":
    main()