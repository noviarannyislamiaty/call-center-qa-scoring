"""FastAPI service: POST /score with a timed transcript, get scorecard JSON.

Run:  uvicorn callqa.api:app --reload
"""
from __future__ import annotations

from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator

from .models import Call, Turn
from .scorecard import OfflineScorer
from .transcript_io import parse_text_transcript

app = FastAPI(title="Call Center QA Scorecard & Compliance AI", version="1.0.0")


class TurnIn(BaseModel):
    speaker: Literal["AGENT", "CUSTOMER", "agent", "customer"]
    start: float = Field(ge=0)
    end: float = Field(ge=0)
    text: str


class ScoreRequest(BaseModel):
    call_id: str = "api-call"
    agent_id: str = "UNKNOWN"
    turns: Optional[list[TurnIn]] = None
    transcript_text: Optional[str] = None
    engine: Literal["offline", "claude"] = "offline"

    @model_validator(mode="after")
    def one_source(self):
        if not self.turns and not self.transcript_text:
            raise ValueError("Provide either 'turns' or 'transcript_text'.")
        return self


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/score")
def score(req: ScoreRequest) -> dict:
    if req.turns:
        call = Call(call_id=req.call_id, agent_id=req.agent_id,
                    turns=[Turn(t.speaker.upper(), t.start, t.end, t.text) for t in req.turns])
    else:
        try:
            call = parse_text_transcript(req.transcript_text, req.call_id, req.agent_id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    if req.engine == "claude":
        from .llm import ClaudeScorer

        if not ClaudeScorer.available():
            raise HTTPException(status_code=400, detail="ANTHROPIC_API_KEY not set; use engine='offline'.")
        return ClaudeScorer().score(call)
    return OfflineScorer().score(call)
