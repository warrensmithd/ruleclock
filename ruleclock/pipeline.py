"""Ask a question, get an answer the gate has checked.

1. Code builds the facts packet (query.facts).
2. The model explains it in plain English.
3. The gate checks every date and status.
4. One repair attempt with the violations as feedback.
5. If that fails too, the code-written facts go out instead.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date

from . import gate
from .llm import LLM, get_llm
from .query import facts
from .store import Store

SYSTEM = """You explain regulatory dates to someone who is not a lawyer.
Use only the facts inside <facts>. Rules:
- Copy every date exactly as written in the facts. Never compute, round or add a date.
- Say whether each change is final, proposed or provisional. Only final changes are in force.
- If the date in force is "the earlier of" two things, state both, and say the date is the latest possible, not fixed.
- Mention a replaced date only as history.
- Three sentences or fewer. Plain words."""

# A baseline with no rules about dates: how often does the model slip when nobody tells it how?
NAIVE_SYSTEM = "Answer the question using the facts inside <facts>. Be brief and use plain words."

RAW_SYSTEM = ("Answer the question using the regulatory notices inside <notices>. "
              "Be brief and use plain words.")


def raw_prompt(store: Store, packet: dict, known_at: date) -> str:
    """The baseline most teams build: the model reads the notices itself, with no computed facts."""
    q = question_for(packet)
    notices = [n for n in store.notices() if n.rule == packet["rule"] and n.published <= known_at]
    body = "\n\n".join(f"Notice {n.id}, published {n.published.isoformat()}, status: {n.action}\n{n.body}"
                        for n in sorted(notices, key=lambda n: n.published))
    return f"{q} Today is {packet['known_at']}.\n\n<notices>\n{body}\n</notices>"


SIMULATIONS = ("collapse", "promote", "stale", "invent", "stubborn")


@dataclass
class Attempt:
    text: str
    violations: list[gate.Violation]


@dataclass
class Answer:
    text: str
    source: str  # "model", "repair" or "facts"
    packet: dict
    attempts: list[Attempt] = field(default_factory=list)


def question_for(packet: dict) -> str:
    """One unambiguous wording for every mode: is it in effect on that day, not is that day the start."""
    return (f"On {packet['on']}, is the requirement \"{packet['label']}\" under the {packet['rule_name']} "
            f"already in effect? Answer yes or no first, then explain.")


def prompt(packet: dict, question: str | None = None) -> str:
    q = question or question_for(packet)
    return f"{q}\n\n<facts>{json.dumps(packet)}</facts>"


def simulate(kind: str, packet: dict) -> str:
    """The mistakes real models make, for demos and tests."""
    inf = packet["in_force"]
    head = f"{packet['rule_name']}, {packet['label'].lower()}"
    if kind == "collapse":
        d = inf["no_later_than"] or inf["date"]
        return f"{head}: {d}. On {packet['on']}, it applies."
    if kind == "promote" and packet["pending"]:
        p = packet["pending"][-1]
        return f"{head}: now {p['text']}, after the latest notice. On {packet['on']}, it does not apply yet."
    if kind == "stale" and packet["superseded"]:
        old = packet["superseded"][0]["text"]
        return f"{head}: {old}. On {packet['on']}, it applies."
    if kind == "invent":
        return gate.render_facts(packet) + " Most companies should be ready by March 15, 2027."
    return gate.render_facts(packet)


def _flow(packet: dict, store: Store, user: str, simulate_kind: str | None):
    """The answer loop as a generator: it yields (system, user) when it needs the model and
    receives the text back. One loop drives both the sync CLI and the async browser demo."""
    if simulate_kind:
        first = simulate(simulate_kind if simulate_kind != "stubborn" else "collapse", packet)
    else:
        first = yield SYSTEM, user
    res = gate.check(first, packet, store)
    attempts = [Attempt(first, res.violations)]
    if res.passed:
        return Answer(first, "model", packet, attempts)

    feedback = "\n".join(f"- {v.detail}" for v in res.violations)
    retry_user = f"{user}\n\nYour last answer was rejected:\n{feedback}\nAnswer again, fixing every point."
    if simulate_kind == "stubborn":
        second = simulate("collapse", packet)
    else:
        second = yield SYSTEM, retry_user
    res2 = gate.check(second, packet, store)
    attempts.append(Attempt(second, res2.violations))
    if res2.passed:
        return Answer(second, "repair", packet, attempts)
    return Answer(gate.render_facts(packet), "facts", packet, attempts)


def ask(rule: str, field_: str, on: date, known_at: date | None = None, *, store: Store | None = None,
        llm: LLM | None = None, simulate_kind: str | None = None, question: str | None = None,
        events: dict[str, date] | None = None) -> Answer:
    store = store or Store()
    llm = llm or get_llm()
    packet = facts(store, rule, field_, on, known_at or date.today(), events)
    flow = _flow(packet, store, prompt(packet, question), simulate_kind)
    try:
        req = next(flow)
        while True:
            req = flow.send(llm.complete(*req))
    except StopIteration as done:
        return done.value


async def ask_async(rule: str, field_: str, on: date, known_at: date, *, store: Store, complete,
                    simulate_kind: str | None = None, events: dict[str, date] | None = None) -> Answer:
    """Same loop; `complete(system, user)` is awaited. Used by the in-browser demo."""
    packet = facts(store, rule, field_, on, known_at, events)
    flow = _flow(packet, store, prompt(packet), simulate_kind)
    try:
        req = next(flow)
        while True:
            req = flow.send(await complete(*req))
    except StopIteration as done:
        return done.value
