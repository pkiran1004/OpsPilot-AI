from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import BaseModel, Field

from backend.auth import get_current_user
from backend.ai_engine import ask_assistant
from backend.llm_provider import enrich_with_local_llm
from backend.rag_engine import apply_hybrid_retrieval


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

    provider: Literal[
        "rules",
        "local_llm"
    ] = "rules"

    retrieval: Literal[
        "keyword",
        "semantic"
    ] = "keyword"


@router.post("/chat")
def chat(request: ChatRequest):

    question = request.question.strip()

    if len(question) < 3:

        raise HTTPException(
            status_code=422,
            detail="Enter a valid question"
        )

    result = ask_assistant(
        question,
        request.source
    )

    if request.retrieval == "semantic":

        result = apply_hybrid_retrieval(
            result
        )

    else:

        result["retrieval_method"] = "keyword"

    if request.provider == "local_llm":

        result = enrich_with_local_llm(
            result
        )

    return result