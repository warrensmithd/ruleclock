"""MCP server: lets any MCP client (Claude Desktop and others) ask about rules.

The client's own model writes the final reply, outside Ruleclock's control. So the
tools hand it answers the gate has already checked, and expose the gate itself:
`verify_answer` lets the client check its draft before it replies.

Run: `python -m ruleclock.mcp_server` (stdio).
"""
from __future__ import annotations

from datetime import date

from . import gate
from .dates import fmt
from .pipeline import ask
from .query import facts
from .store import Store

INSTRUCTIONS = (
    "Ruleclock answers questions about regulatory dates. Dates come from code, never from you. "
    "Call check_date for any question about when a requirement applies, and repeat its 'answer' "
    "text without changing any date or status. If you write your own reply, pass it to "
    "verify_answer first and fix every violation it lists."
)

STORE = Store()


def list_rules() -> list[dict]:
    """Rules Ruleclock knows, with the dated fields their notices set."""
    return STORE.rules()


def rule_history(rule: str) -> list[dict]:
    """Every notice that changed a rule, oldest first, with its status."""
    out = []
    for n in sorted((n for n in STORE.notices() if n.rule == rule), key=lambda n: n.published):
        out.append({"notice": n.id, "published": fmt(n.published), "status": n.action,
                    "changes": [{"field": e.field, "text": e.text} for e in n.effects]})
    return out


def check_date(rule: str, field: str, on: str, known_at: str | None = None) -> dict:
    """Does a requirement apply on a date (YYYY-MM-DD)? Returns a gate-checked answer and its facts."""
    a = ask(rule, field, date.fromisoformat(on), date.fromisoformat(known_at) if known_at else None, store=STORE)
    return {"answer": a.text, "source": a.source, "facts": a.packet,
            "blocked_drafts": [{"text": t.text, "violations": [v.detail for v in t.violations]}
                               for t in a.attempts if t.violations]}


def verify_answer(rule: str, field: str, on: str, answer: str, known_at: str | None = None) -> dict:
    """Check a drafted reply against the facts. Returns passed, plus any violations to fix."""
    packet = facts(STORE, rule, field, date.fromisoformat(on),
                   date.fromisoformat(known_at) if known_at else date.today())
    r = gate.check(answer, packet, STORE)
    return {"passed": r.passed, "violations": [{"kind": v.kind, "detail": v.detail} for v in r.violations]}


TOOLS = (list_rules, rule_history, check_date, verify_answer)


def build():
    try:
        from mcp.server.mcpserver import MCPServer as Server  # mcp 2.x
    except ImportError:
        from mcp.server.fastmcp import FastMCP as Server  # mcp 1.x
    server = Server("ruleclock", instructions=INSTRUCTIONS)
    for fn in TOOLS:
        server.tool()(fn)
    return server


def main() -> None:
    build().run()


if __name__ == "__main__":
    main()
