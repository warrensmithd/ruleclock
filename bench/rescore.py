"""Re-run the current gate over drafts already recorded in a results file. No model calls.

    python bench/rescore.py bench/results-2026-12-08.json
Shows how a gate change would have scored the same drafts, so fixes can be judged on real output.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ruleclock import gate  # noqa: E402
from ruleclock.query import facts  # noqa: E402
from ruleclock.store import Store  # noqa: E402


def main(path: str) -> None:
    data = json.loads(Path(path).read_text())
    store = Store()
    known_at = dt.date.fromisoformat(data["known_at"])
    before, after, changed = Counter(), Counter(), []
    for a in data["answers"]:
        if a["outcome"] == "error":
            continue
        packet = facts(store, a["rule"], a["field"], dt.date.fromisoformat(a["date"]), known_at)
        results = [gate.check(t["text"], packet, store) for t in a["attempts"]]
        new = "passed" if results[0].passed else ("repaired" if len(results) > 1 and results[1].passed else "fell_back")
        before[a["outcome"]] += 1
        after[new] += 1
        if new != a["outcome"]:
            changed.append((a, new, [v.detail for r in results for v in r.violations]))
    n = sum(before.values())
    print(f"{'Outcome':<12} {'Recorded':>9} {'Current gate':>13}")
    for k in ("passed", "repaired", "fell_back"):
        print(f"{k:<12} {before[k]:>9} {after[k]:>13}")
    print(f"\n{len(changed)} of {n} answers change outcome.")
    for a, new, left in changed:
        print(f"- run {a['run']} {a['rule']}.{a['field']} on {a['date']}: {a['outcome']} -> {new}")
        for d in left:
            print(f"    still flagged: {d}")
    print("\nRescoring only re-checks recorded drafts. A draft that passed first time has no recorded "
          "retry, so if the current gate blocks it, it shows as fell_back.")


if __name__ == "__main__":
    main(sys.argv[1])
