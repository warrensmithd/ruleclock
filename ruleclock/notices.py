"""Ingest: load notices and check that every stated effect is quoted from the text.

A notice file is Markdown with YAML front matter. The front matter says which rule
the notice changes and how; the body is the notice itself. Ingest refuses a notice
whose effect isn't written, word for word, in its own body: provenance first.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

from .dates import Expr, parse_expr

ACTIONS = ("final", "proposed", "provisional", "policy")
DEFAULT_DIR = Path(__file__).resolve().parent.parent / "notices"


class NoticeError(ValueError):
    pass


@dataclass
class Effect:
    field: str
    label: str
    text: str
    expr: Expr


@dataclass
class Notice:
    id: str
    rule: str
    rule_name: str
    agency: str
    published: date
    action: str
    body: str
    effects: list[Effect] = field(default_factory=list)
    extra: dict = field(default_factory=dict)


def _norm(s: str) -> str:
    return " ".join(s.split())


def parse_notice(raw: str, source: str = "<text>") -> Notice:
    if not raw.startswith("---"):
        raise NoticeError(f"{source}: missing front matter")
    _, meta_raw, body = raw.split("---", 2)
    meta = yaml.safe_load(meta_raw) or {}
    for key in ("id", "rule", "rule_name", "agency", "published", "action"):
        if key not in meta:
            raise NoticeError(f"{source}: front matter is missing '{key}'")
    if meta["action"] not in ACTIONS:
        raise NoticeError(f"{source}: action must be one of {ACTIONS}, not {meta['action']!r}")
    published = meta["published"]
    if not isinstance(published, date):
        raise NoticeError(f"{source}: published must be a YYYY-MM-DD date")
    body = body.strip()
    effects = []
    for e in meta.get("effects") or []:
        if _norm(e["text"]) not in _norm(body):
            raise NoticeError(f"{source}: effect text {e['text']!r} does not appear in the notice body")
        try:
            expr = parse_expr(e["text"])
        except ValueError as err:
            raise NoticeError(f"{source}: {err}") from err
        effects.append(Effect(e["field"], e["label"], e["text"], expr))
    known = {"id", "rule", "rule_name", "agency", "published", "action", "effects"}
    return Notice(meta["id"], meta["rule"], meta["rule_name"], meta["agency"], published,
                  meta["action"], body, effects, {k: v for k, v in meta.items() if k not in known})


def load_notices(directory: str | Path | None = None) -> list[Notice]:
    d = Path(directory) if directory else DEFAULT_DIR
    notices = [parse_notice(p.read_text(), p.name) for p in sorted(d.glob("*.md"))]
    ids = [n.id for n in notices]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise NoticeError(f"duplicate notice ids: {sorted(dupes)}")
    return notices
