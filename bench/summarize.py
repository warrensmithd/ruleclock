"""Summarize a bench/results-<date>.json file into bench/summary-<date>.md.

    python bench/summarize.py bench/results-2026-12-08.json
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


def pct(vals: list[float], p: float) -> float | None:
    v = sorted(vals)
    if not v:
        return None
    k = (len(v) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def fs(ms):
    return "n/a" if ms is None else f"{ms / 1000:.1f} s"


def share(n: int, d: int) -> str:
    return f"{n / d:.0%} ({n} of {d})" if d else "n/a"


def main(path: str) -> None:
    data = json.loads(Path(path).read_text())
    ans = [a for a in data["answers"] if a["outcome"] != "error"]
    errors = [a for a in data["answers"] if a["outcome"] == "error"]
    outcomes = Counter(a["outcome"] for a in ans)
    first = Counter(v["kind"] for a in ans for v in a["attempts"][0]["violations"])
    blocked_first = sum(1 for a in ans if a["attempts"][0]["violations"])
    calls = [ms for a in ans for ms in a["call_ms"]]

    lines = [f"# Ruleclock benchmark, {data['date']}", "",
             f"Model: {data['provider']}. Prompt: {data.get('prompt', 'ruled')}. {data['runs']} runs of {len(ans) // max(data['runs'], 1)} questions, "
             f"asked as of {data['known_at']}. Every first draft went through the gate; a blocked draft got one "
             "repair attempt, then the code-written facts went out.", "",
             "## Outcomes", "", "| Outcome | Answers |", "| --- | --- |",
             f"| Passed first time | {share(outcomes['passed'], len(ans))} |",
             f"| Repaired | {share(outcomes['repaired'], len(ans))} |",
             f"| Fell back to facts | {share(outcomes['fell_back'], len(ans))} |",
             f"| Request errors | {len(errors)} |", "",
             f"**First drafts blocked:** {share(blocked_first, len(ans))}.", "",
             "## What the gate caught in first drafts", "", "| Violation | Count |", "| --- | --- |"]
    lines += [f"| {k} | {n} |" for k, n in first.most_common()] or ["| none | 0 |"]
    lines += ["", "## By question", "", "| Question | Trap | Passed | Repaired | Fell back |",
              "| --- | --- | --- | --- | --- |"]
    seen = {}
    for a in ans:
        key = (a["rule"], a["field"], a["date"])
        seen.setdefault(key, {"trap": a["trap"], "passed": 0, "repaired": 0, "fell_back": 0})[a["outcome"]] += 1
    for (r, f, on), s in seen.items():
        lines.append(f"| {r}.{f} on {on} | {s['trap']} | {s['passed']} | {s['repaired']} | {s['fell_back']} |")
    lines += ["", "## Latency per model call", "", "| Calls | p50 | p90 | Max |", "| --- | --- | --- | --- |",
              f"| {len(calls)} | {fs(pct(calls, .5))} | {fs(pct(calls, .9))} | {fs(max(calls) if calls else None)} |",
              "", "## Sample blocked first drafts", ""]
    for a in [a for a in ans if a["attempts"][0]["violations"]][:5]:
        lines += [f"**{a['rule']}.{a['field']} on {a['date']}**", "", f"> {a['attempts'][0]['text']}", ""]
        lines += [f"- {v['detail']}" for v in a["attempts"][0]["violations"]] + [""]

    out = Path(path).with_name(Path(path).name.replace("results-", "summary-").replace(".json", ".md"))
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[1])
