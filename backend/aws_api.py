from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from botocore.exceptions import (
    BotoCoreError,
    ClientError
)

from backend.auth import (
    get_current_user,
    operator_required
)

from backend.aws_monitor import (
    AWSConfigurationError,
    get_aws_report,
    archive_aws_report
)


router = APIRouter(
    prefix="/api/v1/aws",
    tags=["AWS Cloud"]
)


@router.get("/report")
def aws_report(
    user=Depends(get_current_user)
):
    try:
        return get_aws_report()

    except AWSConfigurationError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        ) from error

    except (BotoCoreError, ClientError) as error:
        raise HTTPException(
            status_code=503,
            detail=(
                "AWS monitoring unavailable. "
                "Check identity, permissions and region."
            )
        ) from error


@router.post("/reports", status_code=201)
def archive_report(
    user=Depends(operator_required)
):
    try:
        return archive_aws_report()

    except AWSConfigurationError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        ) from error

    except (BotoCoreError, ClientError) as error:
        raise HTTPException(
            status_code=503,
            detail="AWS report upload failed"
        ) from error