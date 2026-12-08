"""HTTP API and demo UI.

Run:  uvicorn ruleclock.server:app --reload
Then open http://localhost:8000

Visitors can add their own notices for a request. Notices they add live only in their
browser and are sent with each request; the server never stores them.
"""
from __future__ import annotations

import time
from datetime import date
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import gate, pipeline
from .dates import describe, fmt
from .llm import get_llm
from .notices import NoticeError, load_notices, parse_notice
from .query import QueryError, facts
from .store import Store

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Ruleclock", version="0.1.0")
llm = get_llm()
BASE = load_notices()
MAX_CUSTOM = 12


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


def to_markdown(n: NoticeIn) -> str:
    meta = {"id": n.id, "rule": n.rule, "rule_name": n.rule_name, "agency": n.agency,
            "published": n.published, "action": n.action,
            "effects": [{"field": n.field, "label": n.label, "text": n.text}] if n.field and n.text else []}
    return f"---\n{yaml.safe_dump(meta, sort_keys=False)}---\n{n.body}\n"


def build_store(custom: list[NoticeIn]) -> Store:
    if len(custom) > MAX_CUSTOM:
        raise HTTPException(400, f"Add at most {MAX_CUSTOM} notices.")
    parsed = []
    for n in custom:
        try:
            parsed.append(parse_notice(to_markdown(n), n.id))
        except NoticeError as e:
            raise HTTPException(400, str(e))
    ids = [n.id for n in BASE + parsed]
    if len(ids) != len(set(ids)):
        raise HTTPException(400, "Each notice needs its own ID.")
    return Store(BASE + parsed)


def history(store: Store, rule: str) -> list[dict]:
    out = []
    for n in sorted((n for n in store.notices() if n.rule == rule), key=lambda n: (n.published, n.id)):
        out.append({"id": n.id, "published": n.published.isoformat(), "published_text": fmt(n.published),
                    "status": n.action, "body": n.body, "agency": n.agency,
                    "effects": [{"field": e.field, "label": e.label, "text": e.text, "expr": describe(e.expr)}
                                for e in n.effects]})
    return out


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/v1/config")
def config():
    store = Store(BASE)
    return {"provider": llm.name, "rules": store.rules(), "simulations": list(pipeline.SIMULATIONS),
            "default_known_at": "2026-12-08", "max_custom": MAX_CUSTOM}


@app.post("/v1/check-notice")
def check_notice(n: NoticeIn):
    """Does a visitor's notice pass ingest? Returns the parsed date expression if so."""
    try:
        parsed = parse_notice(to_markdown(n), n.id)
    except NoticeError as e:
        return {"ok": False, "error": str(e).split(": ", 1)[-1]}
    return {"ok": True, "effects": [{"field": e.field, "expr": describe(e.expr)} for e in parsed.effects]}


@app.post("/v1/rules")
def rules(body: AskIn):
    store = build_store(body.notices)
    return {"rules": store.rules(), "history": history(store, body.rule)}


@app.post("/v1/ask")
def ask(body: AskIn):
    store = build_store(body.notices)
    if body.simulate and body.simulate not in pipeline.SIMULATIONS:
        raise HTTPException(400, f"simulate must be one of {pipeline.SIMULATIONS}")
    start = time.perf_counter()
    try:
        a = pipeline.ask(body.rule, body.field, body.on, body.known_at, store=store, llm=llm,
                         simulate_kind=body.simulate or None)
    except QueryError as e:
        raise HTTPException(400, str(e))
    return {
        "provider": llm.name, "answer": a.text, "source": a.source, "facts": a.packet,
        "attempts": [{"text": t.text, "violations": [vars(v) for v in t.violations]} for t in a.attempts],
        "history": history(store, body.rule),
        "ms": round((time.perf_counter() - start) * 1000),
    }


@app.post("/v1/verify")
def verify(body: VerifyIn):
    """Run the gate on an answer the visitor writes themselves."""
    store = build_store(body.notices)
    try:
        packet = facts(store, body.rule, body.field, body.on, body.known_at)
    except QueryError as e:
        raise HTTPException(400, str(e))
    r = gate.check(body.answer, packet, store)
    return {"passed": r.passed, "violations": [vars(v) for v in r.violations], "facts": packet}
