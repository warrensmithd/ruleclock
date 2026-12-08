"""Date expressions in regulatory text, parsed and evaluated by code.

A notice rarely says just "July 1, 2026". It says "the earlier of January 31, 2027
or 60 days after the effective date of a revised rule". This module turns that
wording into a structure, then works out what it means on a given day, including
when part of it is still unknown.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]
_MONTH_RE = "|".join(m.capitalize() for m in MONTHS)
DATE_RE = re.compile(rf"\b({_MONTH_RE})\s+(\d{{1,2}}),\s+(\d{{4}})\b")
ISO_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
RELATIVE_RE = re.compile(r"^(\d+)\s+days\s+after\s+(.+)$", re.I)


def fmt(d: date) -> str:
    """The one way Ruleclock writes a date: 'January 31, 2027'."""
    return f"{MONTHS[d.month - 1].capitalize()} {d.day}, {d.year}"


def parse_date(text: str) -> date | None:
    text = text.strip()
    m = DATE_RE.fullmatch(text)
    if m:
        return date(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2)))
    m = ISO_RE.fullmatch(text)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def extract_dates(text: str) -> list[tuple[date, str]]:
    """Every written date in a text, with the exact words used."""
    out = []
    for m in DATE_RE.finditer(text):
        out.append((date(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2))), m.group(0)))
    for m in ISO_RE.finditer(text):
        out.append((date(int(m.group(1)), int(m.group(2)), int(m.group(3))), m.group(0)))
    return out


@dataclass(frozen=True)
class Absolute:
    on: date
    kind: str = "absolute"


@dataclass(frozen=True)
class Relative:
    days: int
    event: str  # e.g. "the effective date of a revised rule"
    kind: str = "relative"


@dataclass(frozen=True)
class EarlierOf:
    terms: tuple
    kind: str = "earlier_of"


@dataclass(frozen=True)
class LaterOf:
    terms: tuple
    kind: str = "later_of"


Expr = Absolute | Relative | EarlierOf | LaterOf


def _parse_term(text: str) -> Absolute | Relative:
    text = text.strip().rstrip(".")
    d = parse_date(text)
    if d:
        return Absolute(d)
    m = RELATIVE_RE.match(text)
    if m:
        return Relative(int(m.group(1)), m.group(2).strip())
    raise ValueError(f"Can't read the date in {text!r}")


def parse_expr(text: str) -> Expr:
    t = text.strip()
    for prefix, cls in (("the earlier of ", EarlierOf), ("the later of ", LaterOf)):
        if t.lower().startswith(prefix):
            parts = re.split(r"\s+or\s+|\s+and\s+", t[len(prefix):])
            return cls(tuple(_parse_term(p) for p in parts))
    return _parse_term(t)


@dataclass
class Resolved:
    """What an expression means given the events known so far."""
    date: date | None            # the exact date, if it can be known
    latest: date | None = None   # no later than this
    earliest: date | None = None # no earlier than this
    open_terms: list[str] = field(default_factory=list)  # parts still waiting on an event


def evaluate(expr: Expr, events: dict[str, date] | None = None) -> Resolved:
    events = events or {}
    if isinstance(expr, Absolute):
        return Resolved(expr.on, expr.on, expr.on)
    if isinstance(expr, Relative):
        if expr.event in events:
            d = events[expr.event] + timedelta(days=expr.days)
            return Resolved(d, d, d)
        return Resolved(None, open_terms=[f"{expr.days} days after {expr.event}"])
    parts = [evaluate(t, events) for t in expr.terms]
    known = [p.date for p in parts if p.date]
    open_terms = [o for p in parts for o in p.open_terms]
    if isinstance(expr, EarlierOf):
        latest = min(known) if known else None
        if not open_terms:
            return Resolved(latest, latest, latest)
        # An unknown term can only pull the date earlier, never later.
        return Resolved(None, latest=latest, open_terms=open_terms)
    earliest = max(known) if known else None
    if not open_terms:
        return Resolved(earliest, earliest, earliest)
    return Resolved(None, earliest=earliest, open_terms=open_terms)


def describe(expr: Expr) -> dict:
    """A plain structure for prompts, storage and the MCP layer."""
    if isinstance(expr, Absolute):
        return {"kind": "absolute", "date": fmt(expr.on)}
    if isinstance(expr, Relative):
        return {"kind": "relative", "days": expr.days, "event": expr.event}
    return {"kind": expr.kind, "terms": [describe(t) for t in expr.terms]}
