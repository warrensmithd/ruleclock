"""HTTP API and demo UI.

Run:  uvicorn ruleclock.server:app --reload
Then open http://localhost:8000

Visitors can add their own notices for a request. Notices they add live only in their
browser and are sent with each request; the server never stores them. The handlers live
in api.py, which the claude.ai artifact also runs in the browser.
"""
from __future__ import annotations

import time
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import api
from .llm import get_llm

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Ruleclock", version="0.1.0")
llm = get_llm()


class NoticeIn(BaseModel):
    id: str = Field(max_length=20)
    rule: str = Field(max_length=12)
    rule_name: str = Field(max_length=80)
    agency: str = Field(default="Your agency", max_length=80)
    published: date
    action: str
    field: str | None = Field(default=None, max_length=40)
    label: str | None = Field(default=None, max_length=80)
    text: str | None = Field(default=None, max_length=200)
    body: str = Field(max_length=2000)


class AskIn(BaseModel):
    rule: str
    field: str
    on: date
    known_at: date
    simulate: str | None = None
    notices: list[NoticeIn] = []


class VerifyIn(AskIn):
    answer: str = Field(max_length=3000)


def _call(fn, body: BaseModel, *args):
    try:
        return fn(body.model_dump(), *args)
    except api.ApiError as e:
        raise HTTPException(400, str(e))


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/v1/config")
def config():
    return api.config(llm.name)


@app.post("/v1/check-notice")
def check_notice(n: NoticeIn):
    """Does a visitor's notice pass ingest? Returns the parsed date expression if so."""
    return api.check_notice(n.model_dump())


@app.post("/v1/rules")
def rules(body: AskIn):
    return _call(api.rules, body)


@app.post("/v1/ask")
def ask(body: AskIn):
    start = time.perf_counter()
    out = _call(api.ask, body, llm)
    out["ms"] = round((time.perf_counter() - start) * 1000)
    return out


@app.post("/v1/verify")
def verify(body: VerifyIn):
    """Run the gate on an answer the visitor writes themselves."""
    return _call(api.verify, body)
