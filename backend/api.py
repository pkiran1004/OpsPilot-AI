from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from backend.aws_api import router as aws_router
from backend.operations_api import router as operations_router
from backend.metrics import install_metrics

from backend.system_info import get_system_info
from backend.cpu_monitor import get_cpu_info
from backend.memory_monitor import get_memory_info
from backend.disk_monitor import get_disk_info
from backend.network_monitor import get_network_info
from backend.process_monitor import get_process_info
from backend.uptime_monitor import get_uptime_info
from backend.diagnostics import get_diagnostics
from backend.health_analyzer import analyze_health

from backend.database import get_db, init_db

from backend.ai_api import router as ai_router
from backend.incident_api import router as incident_router
from backend.kubernetes_api import router as kubernetes_router

from backend.auth import (
    router as auth_router,
    get_current_user,
    operator_required
)

from backend.history import (
    save_diagnostic,
    get_history,
    get_record,
    serialize_record
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="OpsPilot AI",
    description="Infrastructure Diagnostic and Automation API",
    version="1.0.0",
    lifespan=lifespan
)


@app.exception_handler(RequestValidationError)
async def safe_validation_error(_request: Request, error: RequestValidationError):
    # Do not echo submitted logs/passwords in validation responses.
    details = [
        {"loc": item["loc"], "type": item["type"], "msg": item["msg"]}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


install_metrics(app)

app.include_router(auth_router)
app.include_router(kubernetes_router)
app.include_router(ai_router)
app.include_router(incident_router)
app.include_router(aws_router)
app.include_router(operations_router)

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


@app.get(
    "/api/v1/system",
    dependencies=[Depends(get_current_user)]
)
def system():
    return collect_resource(get_system_info)


@app.get(
    "/api/v1/cpu",
    dependencies=[Depends(get_current_user)]
)
def cpu():
    return collect_resource(get_cpu_info)


@app.get(
    "/api/v1/memory",
    dependencies=[Depends(get_current_user)]
)
def memory():
    return collect_resource(get_memory_info)


@app.get(
    "/api/v1/disk",
    dependencies=[Depends(get_current_user)]
)
def disk():
    return collect_resource(get_disk_info)


@app.get(
    "/api/v1/network",
    dependencies=[Depends(get_current_user)]
)
def network():
    return collect_resource(get_network_info)


@app.get(
    "/api/v1/processes",
    dependencies=[Depends(get_current_user)]
)
def processes():
    return collect_resource(get_process_info)


@app.get(
    "/api/v1/uptime",
    dependencies=[Depends(get_current_user)]
)
def uptime():
    return collect_resource(get_uptime_info)


@app.get(
    "/api/v1/diagnostics",
    dependencies=[Depends(get_current_user)]
)
def diagnostics():

    report = get_diagnostics()

    report["health_analysis"] = analyze_health(report)

    return report


@app.get("/dashboard", include_in_schema=False)
def dashboard():

    dashboard_path = (
        Path(__file__).resolve().parents[1]
        / "frontend"
        / "dashboard.html"
    )

    return FileResponse(dashboard_path)


@app.post(
    "/api/v1/history",
    status_code=201,
    dependencies=[Depends(operator_required)]
)
def create_history(
    db: Session = Depends(get_db)
):

    report = get_diagnostics()

    report["health_analysis"] = analyze_health(report)

    record = save_diagnostic(db, report)

    return serialize_record(record)


@app.get(
    "/api/v1/history",
    dependencies=[Depends(get_current_user)]
)
def diagnostic_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):

    records = get_history(db, limit, offset)

    return [
        serialize_record(record)
        for record in records
    ]


@app.get(
    "/api/v1/history/{record_id}",
    dependencies=[Depends(get_current_user)]
)
def diagnostic_record(
    record_id: int,
    db: Session = Depends(get_db)
):

    record = get_record(db, record_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Diagnostic record not found"
        )

    return serialize_record(
        record,
        include_report=True
    )


@app.get("/ready")
def readiness(
    db: Session = Depends(get_db)
):

    try:
        db.execute(text("SELECT 1"))

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    return {
        "status": "ready"
    }


# React dashboard configuration

react_dist = (
    Path(__file__).resolve().parents[1]
    / "frontend"
    / "react-app"
    / "dist"
)


if react_dist.is_dir():

    app.mount(
        "/ui",
        StaticFiles(
            directory=str(react_dist),
            html=True
        ),
        name="react_dashboard"
    )