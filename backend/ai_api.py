from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import BaseModel, Field

from backend.auth import get_current_user
from backend.ai_engine import ask_assistant


router = APIRouter(
    prefix="/api/v1/ai",
    tags=["AI Assistant"],
    dependencies=[Depends(get_current_user)]
)


class ChatRequest(BaseModel):

    question: str = Field(
        min_length=3,
        max_length=500
    )

    source: Literal[
        "knowledge",
        "system",
        "kubernetes"
    ] = "knowledge"


@router.post("/chat")
def chat(request: ChatRequest):

    question = request.question.strip()

    if len(question) < 3:

        raise HTTPException(
            status_code=422,
            detail="Enter a valid question"
        )

    return ask_assistant(
        question,
        request.source
    )