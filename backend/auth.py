import os
from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm
)
from pwdlib import PasswordHash
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User


ALGORITHM = "HS256"
ISSUER = "opspilot-ai"
AUDIENCE = "opspilot-api"
ACCESS_TOKEN_MINUTES = 30

password_hasher = PasswordHash.recommended()
dummy_hash = password_hasher.hash("unused-dummy-password")

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login"
)

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"]
)


class RegisterRequest(BaseModel):

    username: str = Field(
        min_length=3,
        max_length=64,
        pattern=r"^[a-zA-Z0-9_.-]+$"
    )

    password: str = Field(
        min_length=12,
        max_length=128
    )

    role: Literal[
        "admin",
        "operator",
        "viewer"
    ] = "viewer"


def get_jwt_secret():
    secret = os.getenv("OPSPILOT_JWT_SECRET", "")

    if len(secret) < 32:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured"
        )

    return secret


def get_user(db: Session, username: str):

    statement = select(User).where(
        User.username == username.lower()
    )

    return db.scalar(statement)


def create_user(db: Session, request: RegisterRequest):

    user = User(
        username=request.username.lower(),
        password_hash=password_hasher.hash(
            request.password
        ),
        role=request.role,
        is_active=True
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

        return user

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Username already exists"
        )


def create_access_token(user: User):

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user.id),
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_MINUTES
        )
    }

    return jwt.encode(
        payload,
        get_jwt_secret(),
        algorithm=ALGORITHM
    )


def unauthorized():

    return HTTPException(
        status_code=401,
        detail="Invalid or expired credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):

    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={
                "require": [
                    "sub", "exp", "iat", "iss", "aud"
                ]
            }
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized()

    user = db.get(User, user_id)

    if (
        user is None
        or not user.is_active
        or user.role not in ["admin", "operator", "viewer"]
    ):
        raise unauthorized()

    return user


def require_roles(*allowed_roles):

    def check_role(
        user: User = Depends(get_current_user)
    ):

        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions"
            )

        return user

    return check_role


admin_required = require_roles("admin")

operator_required = require_roles(
    "admin",
    "operator"
)


@router.post("/login")
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    if len(form.password) > 128:
        raise unauthorized()

    user = get_user(db, form.username)

    stored_hash = (
        user.password_hash if user else dummy_hash
    )

    valid = password_hasher.verify(
        form.password,
        stored_hash
    )

    if not user or not valid or not user.is_active:
        raise unauthorized()

    return {
        "access_token": create_access_token(user),
        "token_type": "bearer"
    }


@router.post(
    "/register",
    status_code=201,
    dependencies=[Depends(admin_required)]
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):

    user = create_user(db, request)

    return {
        "id": user.id,
        "username": user.username,
        "role": user.role
    }


@router.get("/me")
def current_user(
    user: User = Depends(get_current_user)
):

    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": user.is_active
    }