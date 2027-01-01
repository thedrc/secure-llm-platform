"""The HTTP API."""

import logging
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.config import Settings
from app.llm import LLMClient, LLMError, LLMTimeout

logger = logging.getLogger("uvicorn.error")
app = FastAPI(title="Secure LLM Platform")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    temperature: float | None = Field(default=None, ge=0, le=2)


class ChatResponse(BaseModel):
    answer: str
    model: str


@lru_cache
def get_llm() -> LLMClient:
    return LLMClient(Settings())


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat")
async def chat(request: ChatRequest, llm: Annotated[LLMClient, Depends(get_llm)]) -> ChatResponse:
    # Callers get a generic error. The reason goes to our logs, never the prompt.
    try:
        answer = await llm.chat(request.message, request.temperature)
    except LLMTimeout as error:
        logger.warning("LLM call failed: %s", error)
        raise HTTPException(504, "The model took too long to answer") from error
    except LLMError as error:
        logger.warning("LLM call failed: %s", error)
        raise HTTPException(502, "The model is unavailable") from error
    return ChatResponse(answer=answer, model=llm.settings.llm_model)
