"""The as-of query: what is in force for a rule, and does it apply on a given day?

Everything here is code. The answer packet it returns is the only thing the model
is allowed to talk about.
"""
from __future__ import annotations

from datetime import date, timedelta

from .dates import Relative, evaluate, extract_dates, fmt, parse_expr
from .store import Store

STATUS_WORDS = {"proposed": ("proposed", "proposal"), "provisional": ("provisional",)}


class QueryError(LookupError):
    pass


def facts(store: Store, rule: str, field: str, on: date, known_at: date,
          events: dict[str, date] | None = None) -> dict:
    """The facts packet for one rule field, as known on `known_at`, asked about `on`."""
    rows = store.effects(rule, field, known_at)
    if not rows:
        raise QueryError(f"No notice published by {fmt(known_at)} sets {rule}.{field}")
    finals = [r for r in rows if r["action"] == "final"]
    if not finals:
        raise QueryError(f"No final notice sets {rule}.{field} yet")
    cur = finals[-1]
    expr = parse_expr(cur["text"])
    res = evaluate(expr, events, known_at)
    pending = [r for r in rows if r["action"] in STATUS_WORDS and r["published"] > cur["published"]]
    notice = store.notice(cur["notice_id"])

    if res.date:
        applies = "yes" if on >= res.date else "no"
    elif res.latest and on >= res.latest:
        applies = "yes"
    elif res.earliest and on < res.earliest:
        applies = "no"
    else:
        applies = "depends"

    # When the answer depends on an event, code works out the cutoff so the model never has to:
    # "it applies on `on` only if the event happened on or before this date".
    cutoffs, ruled_out = [], []
    for t in getattr(expr, "terms", ()):
        if not isinstance(t, Relative) or t.event in (events or {}):
            continue
        if applies == "depends":
            cutoffs.append({"event": t.event, "on_or_before": fmt(on - timedelta(days=t.days))})
        if res.date and expr.kind == "earlier_of":
            # The condition can no longer bite: it would have needed the event by this date.
            ruled_out.append({"term": f"{t.days} days after {t.event}", "event": t.event,
                              "event_needed_by": fmt(res.date - timedelta(days=t.days)),
                              "not_recorded_by": fmt(known_at)})

    return {
        "rule": rule,
        "rule_name": notice.rule_name,
        "agency": notice.agency,
        "field": field,
        "label": cur["label"],
        "on": fmt(on),
        "known_at": fmt(known_at),
        "in_force": {
            "notice": cur["notice_id"],
            "published": fmt(date.fromisoformat(cur["published"])),
            "text": cur["text"],
            "kind": expr.kind,
            "date": fmt(res.date) if res.date else None,
            "no_later_than": fmt(res.latest) if res.latest and not res.date else None,
            "no_earlier_than": fmt(res.earliest) if res.earliest and not res.date else None,
            "open_terms": res.open_terms,
        },
        "applies_on_date": applies,
        "applies_only_if": cutoffs,
        "condition_ruled_out": ruled_out,
        "superseded": [{"notice": r["notice_id"], "text": r["text"],
                        "published": fmt(date.fromisoformat(r["published"]))} for r in finals[:-1]],
        "pending": [{"notice": r["notice_id"], "status": r["action"], "text": r["text"],
                     "published": fmt(date.fromisoformat(r["published"]))} for r in pending],
        "policies": [{"notice": p.id, "published": fmt(p.published)} for p in store.policies(rule, known_at)],
    }


def allowed_dates(packet: dict, store: Store) -> set[date]:
    """Every date a correct answer could mention: from the packet and its source notices."""
    out: set[date] = set()
    texts = [packet["on"], packet["known_at"], packet["in_force"]["text"], packet["in_force"]["published"]]
    for key in ("superseded", "pending", "policies"):
        for item in packet[key]:
            texts += [item.get("text", ""), item["published"]]
    texts += [c["on_or_before"] for c in packet.get("applies_only_if", [])]
    texts += [c["event_needed_by"] for c in packet.get("condition_ruled_out", [])]
    for k in ("date", "no_later_than", "no_earlier_than"):
        if packet["in_force"][k]:
            texts.append(packet["in_force"][k])
    ids = [packet["in_force"]["notice"]] + [i["notice"] for i in packet["pending"]]
    texts += [store.notice(i).body for i in ids]
    for t in texts:
        out |= {d for d, _ in extract_dates(t)}
    return out
