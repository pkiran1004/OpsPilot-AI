from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from kubernetes.client.exceptions import ApiException
from kubernetes.config.config_exception import ConfigException
from urllib3.exceptions import HTTPError

from backend.auth import get_current_user
from backend.kubernetes_monitor import get_kubernetes_report


router = APIRouter(
    prefix="/api/v1/kubernetes",
    tags=["Kubernetes"],
    dependencies=[Depends(get_current_user)]
)


@router.get("/report")
def kubernetes_report():

    try:
        return get_kubernetes_report()

    except (
        ApiException,
        ConfigException,
        RuntimeError,
        HTTPError,
        OSError,
    ValueError
    ):

        raise HTTPException(
            status_code=503,
            detail="Kubernetes monitoring unavailable"
        )