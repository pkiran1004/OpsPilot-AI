"""Low-cardinality service telemetry; no user identifiers or diagnostic payloads."""
from time import perf_counter

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from starlette.responses import Response

from backend.config import PROJECT_VERSION

registry = CollectorRegistry()
requests = Counter("opspilot_http_requests_total", "HTTP requests", ["method", "route", "status"], registry=registry)
duration = Histogram("opspilot_http_request_duration_seconds", "HTTP request duration", ["route"], registry=registry)
inflight = Gauge("opspilot_http_inflight_requests", "In-flight HTTP requests", registry=registry)
build = Gauge("opspilot_build_info", "Application build", ["version"], registry=registry)
build.labels(version=PROJECT_VERSION).set(1)


def install_metrics(app):
    @app.middleware("http")
    async def observe(request, call_next):
        if request.url.path == "/metrics":
            return await call_next(request)
        start = perf_counter()
        status = 500
        inflight.inc()
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            route = getattr(request.scope.get("route"), "path", None)
            if request.url.path == "/ui" or request.url.path.startswith("/ui/"):
                route = "/ui/*"
            route = route or "unmatched"
            method = request.method if request.method in {"GET", "POST", "PATCH", "PUT", "DELETE", "HEAD", "OPTIONS"} else "OTHER"
            requests.labels(method, route, str(status)).inc()
            duration.labels(route).observe(perf_counter() - start)
            inflight.dec()

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(generate_latest(registry), headers={"Content-Type": CONTENT_TYPE_LATEST})
