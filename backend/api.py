from fastapi import FastAPI, HTTPException
from pathlib import Path
from fastapi.responses import FileResponse
from backend.system_info import get_system_info
from backend.cpu_monitor import get_cpu_info
from backend.memory_monitor import get_memory_info
from backend.disk_monitor import get_disk_info
from backend.network_monitor import get_network_info
from backend.process_monitor import get_process_info
from backend.uptime_monitor import get_uptime_info
from backend.diagnostics import get_diagnostics
from backend.health_analyzer import analyze_health


app = FastAPI(
    title="OpsPilot AI",
    description="Infrastructure Diagnostic and Automation API",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "application": "OpsPilot AI",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "mode": "offline"
    }


def collect_resource(collector):
    try:
        return collector()

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Resource diagnostics unavailable"
        )


@app.get("/api/v1/system")
def system_info():
    return collect_resource(get_system_info)


@app.get("/api/v1/cpu")
def cpu_info():
    return collect_resource(get_cpu_info)


@app.get("/api/v1/memory")
def memory_info():
    return collect_resource(get_memory_info)


@app.get("/api/v1/disk")
def disk_info():
    return collect_resource(get_disk_info)


@app.get("/api/v1/network")
def network_info():
    return collect_resource(get_network_info)


@app.get("/api/v1/processes")
def process_info():
    return collect_resource(get_process_info)


@app.get("/api/v1/uptime")
def uptime_info():
    return collect_resource(get_uptime_info)


@app.get("/api/v1/diagnostics")
def diagnostics():
    report = get_diagnostics()
    report["health_analysis"] = analyze_health(report)

    return report