"""The demo's request handlers in plain Python: no web framework.

The FastAPI server wraps these, and the claude.ai artifact runs this same file in the
browser under Pyodide. Requests and responses are plain dicts.
"""
from __future__ import annotations

from datetime import date

import yaml

from . import gate, pipeline
from .dates import describe, fmt
from .notices import NoticeError, load_notices, parse_notice
from .query import QueryError, facts
from .store import Store

MAX_CUSTOM = 12
DEFAULT_KNOWN_AT = "2026-12-08"
LIMITS = {"id": 20, "rule": 12, "rule_name": 80, "agency": 80, "field": 40, "label": 80, "text": 200, "body": 2000}
_BASE: list | None = None


class ApiError(Exception):
    """A bad request: the message is safe to show the visitor."""


def base_notices(directory=None) -> list:
    global _BASE
    if _BASE is None or directory:
        _BASE = load_notices(directory)
    return _BASE


def _day(v, name: str) -> date:
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        raise ApiError(f"{name} must be a YYYY-MM-DD date")


def to_markdown(n: dict) -> str:
    for k, cap in LIMITS.items():
        if n.get(k) is not None and len(str(n[k])) > cap:
            raise ApiError(f"{k} is too long (at most {cap} characters)")
    meta = {"id": n["id"], "rule": n["rule"], "rule_name": n["rule_name"], "agency": n.get("agency") or "Your agency",
            "published": _day(n["published"], "published"), "action": n["action"],
            "effects": [{"field": n["field"], "label": n.get("label"), "text": n["text"]}]
            if n.get("field") and n.get("text") else []}
    return f"---\n{yaml.safe_dump(meta, sort_keys=False)}---\n{n['body']}\n"


def build_store(custom: list[dict]) -> Store:
    if len(custom) > MAX_CUSTOM:
        raise ApiError(f"Add at most {MAX_CUSTOM} notices.")
    parsed = []
    for n in custom:
        try:
            parsed.append(parse_notice(to_markdown(n), n["id"]))
        except NoticeError as e:
            raise ApiError(str(e))
    ids = [n.id for n in base_notices() + parsed]
    if len(ids) != len(set(ids)):
        raise ApiError("Each notice needs its own ID.")
    return Store(base_notices() + parsed)


def history(store: Store, rule: str) -> list[dict]:
    out = []
    for n in sorted((n for n in store.notices() if n.rule == rule), key=lambda n: (n.published, n.id)):
        out.append({"id": n.id, "published": n.published.isoformat(), "published_text": fmt(n.published),
                    "status": n.action, "body": n.body, "agency": n.agency,
                    "effects": [{"field": e.field, "label": e.label, "text": e.text, "expr": describe(e.expr)}
                                for e in n.effects]})
    return out


def config(provider: str) -> dict:
    return {"provider": provider, "rules": Store(base_notices()).rules(), "simulations": list(pipeline.SIMULATIONS),
            "default_known_at": DEFAULT_KNOWN_AT, "max_custom": MAX_CUSTOM}


def check_notice(n: dict) -> dict:
    try:
        parsed = parse_notice(to_markdown(n), n["id"])
    except (NoticeError, ApiError) as e:
        return {"ok": False, "error": str(e).split(": ", 1)[-1]}
    return {"ok": True, "effects": [{"field": e.field, "expr": describe(e.expr)} for e in parsed.effects]}


def rules(body: dict) -> dict:
    store = build_store(body.get("notices") or [])
    return {"rules": store.rules(), "history": history(store, body.get("rule") or "SRR")}


def _sim(body: dict) -> str | None:
    s = body.get("simulate") or None
    if s and s not in pipeline.SIMULATIONS:
        raise ApiError(f"simulate must be one of {pipeline.SIMULATIONS}")
    return s


def answer_json(a: pipeline.Answer, store: Store, rule: str, provider: str) -> dict:
    return {"provider": provider, "answer": a.text, "source": a.source, "facts": a.packet,
            "attempts": [{"text": t.text, "violations": [vars(v) for v in t.violations]} for t in a.attempts],
            "history": history(store, rule)}


def ask(body: dict, llm) -> dict:
    store = build_store(body.get("notices") or [])
    try:
        a = pipeline.ask(body["rule"], body["field"], _day(body["on"], "on"), _day(body["known_at"], "known_at"),
                         store=store, llm=llm, simulate_kind=_sim(body))
    except QueryError as e:
        raise ApiError(str(e))
    return answer_json(a, store, body["rule"], llm.name)


async def ask_async(body: dict, complete, provider: str) -> dict:
    store = build_store(body.get("notices") or [])
    try:
        a = await pipeline.ask_async(body["rule"], body["field"], _day(body["on"], "on"),
                                     _day(body["known_at"], "known_at"), store=store, complete=complete,
                                     simulate_kind=_sim(body))
    except QueryError as e:
        raise ApiError(str(e))
    return answer_json(a, store, body["rule"], provider)


def verify(body: dict) -> dict:
    store = build_store(body.get("notices") or [])
    try:
        packet = facts(store, body["rule"], body["field"], _day(body["on"], "on"), _day(body["known_at"], "known_at"))
    except QueryError as e:
        raise ApiError(str(e))
    r = gate.check(str(body.get("answer", ""))[:3000], packet, store)
    return {"passed": r.passed, "violations": [vars(v) for v in r.violations], "facts": packet}
