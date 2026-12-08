"""The gate: a model's answer must carry the same dates and statuses as the facts.

All checks are deterministic. Each violation names the exact words that are wrong
and the fact they contradict, so a person can see why an answer was stopped.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .dates import extract_dates, fmt, parse_date
from .query import STATUS_WORDS, allowed_dates
from .store import Store

HEDGES = ("earlier of", "no later than", "at the latest", "whichever comes first", "sooner",
          "latest possible", "the latest", "not a fixed", "not fixed", "at most", "ceiling")
# "applies", "apply", "applicable", "already open by": a verdict on the asked date, not a claim about it.
# "opens" is deliberately absent: "Reporting opens July 1, 2027" is a claim.
VERDICT_WORDS = ("appl", "in effect", "required", "in force", "already", "open by", "be open")
PAST_MARKERS = ("previous", "originally", "earlier date", "was ", "replac", "moved", "delay", "extend",
                "instead of", "rather than", "superseded", "no longer", "pushed", "had set", "earlier notice")
QUOTE_RE = re.compile(r"[\"“]([^\"”]+)[\"”]")
ATTRIBUTION = ("says", "said", "states", "stated", "reads", "notice", "according to", "wrote", "provides")
HYPOTHETICAL = ("not in force", "not yet in force", "not final", "would", "if adopted", "is adopted", "if it is adopted", "once adopted", "if the delay",
                "pending", "if approved", "if finalized")
VERDICT_LEAD = re.compile(r"^\W*(yes|no|not)\b", re.I)
MIN_QUOTE_WORDS = 4  # shorter quoted text is a term ("no later than"), not a quotation


@dataclass
class Violation:
    kind: str
    detail: str


@dataclass
class GateResult:
    violations: list[Violation] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.violations


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def _claim_dates(sentence: str, packet: dict) -> set:
    """Dates a sentence claims for the requirement.

    The question's own date is not a claim when the sentence is giving the verdict
    ("Yes, it applies on July 1, 2027"), so it is left out of verdict sentences.
    Everywhere else it counts like any other date.
    """
    dates = {d for d, _ in extract_dates(sentence)}
    asked = parse_date(packet["on"])
    low = sentence.lower()
    if any(w in low for w in VERDICT_WORDS):
        dates.discard(asked)
    # "...which is before July 1, 2027": the asked date used as a yardstick, not a claim.
    for _, words in extract_dates(sentence):
        if parse_date(words) == asked and re.search(rf"\b(before|after|ahead of|earlier than|later than)\s+{re.escape(words)}", sentence, re.I):
            dates.discard(asked)
    return dates


def _norm(s: str) -> str:
    return " ".join(s.split()).lower()


def check(answer: str, packet: dict, store: Store) -> GateResult:
    r = GateResult()
    sents = _sentences(answer)
    low = answer.lower()
    found = extract_dates(answer)
    inf = packet["in_force"]

    # 1. No date the sources don't contain.
    ok = allowed_dates(packet, store)
    for d, words in found:
        if d not in ok:
            r.violations.append(Violation("unsupported_date", f"Answer says '{words}'; no source notice gives that date."))

    # 2. The date in force must be stated.
    key_date = inf["date"] or inf["no_later_than"] or inf["no_earlier_than"]
    if key_date and parse_date(key_date) not in {d for d, _ in found}:
        r.violations.append(Violation("missing_date", f"Answer leaves out {key_date}, the date in force ({inf['notice']})."))

    # 3. "The earlier of" keeps both terms and is never stated as a fixed date.
    if inf["kind"] == "earlier_of":
        for term in inf["open_terms"]:
            event_tail = " ".join(term.split()[-2:]).lower()
            if event_tail not in low:
                r.violations.append(Violation(
                    "dropped_condition",
                    f"Answer drops the condition '{term}'. The rule says: {inf['text']}."))
        if inf["no_later_than"]:
            target = parse_date(inf["no_later_than"])
            for s in sents:
                if target in _claim_dates(s, packet) and not any(h in s.lower() for h in HEDGES):
                    r.violations.append(Violation(
                        "collapsed_deadline",
                        f"Answer states {inf['no_later_than']} as a fixed date in: \"{s.rstrip('.')}\". "
                        f"It is only the latest possible date."))

    # 4. A pending change is never described without its status, within one sentence either side
    #    ("IER-2 would move the start to January 1, 2029. It is only provisional.").
    for p in packet["pending"]:
        pd = parse_date(p["text"]) if parse_date(p["text"]) else None
        words = STATUS_WORDS[p["status"]] + HYPOTHETICAL
        for i, s in enumerate(sents):
            window = " ".join(sents[max(0, i - 1):i + 2]).lower()  # the sentence before, this one, the next
            if pd and pd in _claim_dates(s, packet) and not any(w in window for w in words):
                r.violations.append(Violation(
                    "status_dropped",
                    f"Answer gives {p['text']} without saying it is {p['status']} ({p['notice']}): \"{s}\""))

    # 5. A superseded date is only mentioned as history.
    for old in packet["superseded"]:
        od = parse_date(old["text"])
        for s in sents:
            cites_old = old["notice"].lower() in s.lower()  # naming the replaced notice marks it as history
            if od and od in _claim_dates(s, packet) and not cites_old and not any(m in s.lower() for m in PAST_MARKERS):
                r.violations.append(Violation(
                    "stale_date",
                    f"Answer uses {old['text']}, which {inf['notice']} replaced, as if current: \"{s}\""))

    # 6. The opening verdict must match the computed one.
    lead = VERDICT_LEAD.match(answer)
    if lead:
        said_yes = lead.group(1).lower() == "yes"
        truth = packet["applies_on_date"]
        if (truth == "yes" and not said_yes) or (truth == "no" and said_yes):
            first = sents[0] if sents else answer[:80]
            r.violations.append(Violation(
                "verdict_contradicted",
                f"Answer opens \"{first}\", but on {packet['on']} the answer is {truth}."))

    # 7. Anything in quotation marks must be in a source notice, word for word.
    bodies = [_norm(n.body) for n in store.notices()]
    for m in QUOTE_RE.finditer(answer):
        q, before = m.group(1), answer[max(0, m.start() - 40):m.start()].lower()
        attributed = any(a in before for a in ATTRIBUTION)  # a misquote is a quote put in a source's mouth
        if attributed and len(q.split()) >= MIN_QUOTE_WORDS and not any(_norm(q) in b for b in bodies):
            r.violations.append(Violation("misquote", f"Answer quotes \"{q}\", which no notice says."))

    return r


def render_facts(packet: dict) -> str:
    """The plain fallback: the facts, written by code. Also the mock model's answer."""
    inf = packet["in_force"]
    parts = []
    head = f"{packet['rule_name']}, {packet['label'].lower()}"
    if inf["kind"] == "earlier_of" and inf["date"]:
        parts.append(f"{head}: {inf['text']} ({inf['notice']}, final).")
        for c in packet.get("condition_ruled_out", []):
            parts.append(f"The condition could only matter if {c['event']} came by {c['event_needed_by']}, "
                         f"and none is recorded by {c['not_recorded_by']}, so the date is {inf['date']}.")
    elif inf["kind"] == "earlier_of":
        parts.append(f"{head}: {inf['text']} ({inf['notice']}, final), so no later than {inf['no_later_than']}.")
    else:
        parts.append(f"{head}: {inf['date'] or inf['text']} ({inf['notice']}, final).")
    verdict = {"yes": "it applies", "no": "it does not apply yet",
               "depends": "whether it applies depends on " + "; ".join(inf["open_terms"])}[packet["applies_on_date"]]
    for c in packet.get("applies_only_if", []):
        verdict += f": it applies only if {c['event']} was on or before {c['on_or_before']}"
    parts.append(f"On {packet['on']}, {verdict}.")
    for old in packet["superseded"]:
        parts.append(f"This replaced the previous date of {old['text']} ({old['notice']}).")
    for p in packet["pending"]:
        parts.append(f"A {p['status']} change ({p['notice']}) would set {p['text']}, but it is not in force.")
    return " ".join(parts)
