from datetime import datetime, timezone

from backend.config import PROJECT_NAME, PROJECT_VERSION
from backend.cpu_monitor import get_cpu_info
from backend.disk_monitor import get_disk_info
from backend.memory_monitor import get_memory_info
from backend.network_monitor import get_network_info
from backend.process_monitor import get_process_info
from backend.system_info import get_system_info
from backend.uptime_monitor import get_uptime_info


def safe_collect(function):
    try:
        return {
            "status": "SUCCESS",
            "data": function()
        }

    except Exception as error:
        return {
            "status": "FAILED",
            "error": type(error).__name__
        }


def get_diagnostics():
    return {
        "application": PROJECT_NAME,
        "version": PROJECT_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system": safe_collect(get_system_info),
        "cpu": safe_collect(get_cpu_info),
        "memory": safe_collect(get_memory_info),
        "disk": safe_collect(get_disk_info),
        "network": safe_collect(get_network_info),
        "processes": safe_collect(get_process_info),
        "uptime": safe_collect(get_uptime_info)
    }