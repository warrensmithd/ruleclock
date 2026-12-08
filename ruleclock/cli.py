"""Command line: `ruleclock rules`, `ruleclock history`, `ruleclock ask`."""
from __future__ import annotations

import argparse
import json
from datetime import date

from .dates import fmt
from .pipeline import SIMULATIONS, ask
from .store import Store


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="ruleclock", description="Regulatory dates as data.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("rules", help="List rules and the fields notices set")
    h = sub.add_parser("history", help="Every notice that changed a rule, oldest first")
    h.add_argument("rule")
    a = sub.add_parser("ask", help="Does a requirement apply on a date?")
    a.add_argument("rule")
    a.add_argument("field")
    a.add_argument("--on", required=True, type=date.fromisoformat, help="YYYY-MM-DD")
    a.add_argument("--known-at", type=date.fromisoformat, default=None,
                   help="Only use notices published by this date (default: today)")
    a.add_argument("--simulate", choices=SIMULATIONS, help="Force a typical model mistake on the first draft")
    a.add_argument("--json", action="store_true", help="Print the facts packet and every attempt")
    args = p.parse_args(argv)

    store = Store()
    if args.cmd == "rules":
        for r in store.rules():
            print(f"{r['rule']:5} {r['name']} ({r['agency']}): {', '.join(r['fields']) or 'no dated fields'}")
        return
    if args.cmd == "history":
        for n in sorted((n for n in store.notices() if n.rule == args.rule), key=lambda n: n.published):
            changes = "; ".join(f"{e.field} = {e.text}" for e in n.effects) or "no change"
            print(f"{fmt(n.published)}  {n.id:6} {n.action:11} {changes}")
        return

    ans = ask(args.rule, args.field, args.on, args.known_at, store=store, simulate_kind=args.simulate)
    if args.json:
        print(json.dumps({"packet": ans.packet, "source": ans.source,
                          "attempts": [{"text": t.text, "violations": [v.detail for v in t.violations]}
                                       for t in ans.attempts]}, indent=2))
        return
    for i, t in enumerate(ans.attempts, 1):
        if t.violations:
            print(f"Attempt {i} blocked:")
            for v in t.violations:
                print(f"  - {v.detail}")
    print(f"\n[{ans.source}] {ans.text}")


if __name__ == "__main__":
    main()
