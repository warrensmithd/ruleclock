"""Benchmark: send every question to a model and record what the gate does with each draft.

    set -a && source .env && set +a          # RULECLOCK_PROVIDER=anthropic or openai, plus a key
    python bench/run.py --runs 3
Writes bench/results-<date>.json. Summarize with bench/summarize.py.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ruleclock import gate  # noqa: E402
from ruleclock.llm import get_llm  # noqa: E402
from ruleclock.pipeline import NAIVE_SYSTEM, RAW_SYSTEM, SYSTEM, prompt, raw_prompt  # noqa: E402
from ruleclock.query import facts  # noqa: E402
from ruleclock.store import Store  # noqa: E402


class TimedLLM:
    """Wraps a provider to record each call's latency; replies are unchanged."""

    def __init__(self, llm):
        self.llm, self.name, self.calls = llm, llm.name, []

    def complete(self, system: str, user: str) -> str:
        t0 = time.perf_counter()
        out = self.llm.complete(system, user)
        self.calls.append(round((time.perf_counter() - t0) * 1000, 1))
        return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--provider", default=None, help="Overrides RULECLOCK_PROVIDER")
    ap.add_argument("--prompt", choices=("ruled", "naive", "raw"), default="ruled",
                    help="ruled: the shipped prompt with date rules. naive: computed facts, no rules. "
                         "raw: the model reads the notices itself, no computed facts")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    spec = yaml.safe_load((ROOT / "bench" / "questions.yaml").read_text())
    known_at = spec["known_at"]
    store = Store()
    llm = get_llm(args.provider)
    system = {"ruled": SYSTEM, "naive": NAIVE_SYSTEM, "raw": RAW_SYSTEM}[args.prompt]
    today = dt.date.today().isoformat()
    suffix = "" if args.prompt == "ruled" else f"-{args.prompt}"
    out = Path(args.out or ROOT / "bench" / f"results-{today}{suffix}.json")
    data = {"date": today, "runs": args.runs, "known_at": known_at.isoformat(), "prompt": args.prompt,
            "provider": "mock" if llm.name == "mock" else "hosted model",  # no vendor names in results
            "answers": []}

    if llm.name == "mock":
        print("WARNING: provider is mock. The mock always answers correctly, so these results measure nothing.\n"
              "Set RULECLOCK_PROVIDER=anthropic or openai, with a key, to benchmark a real model.", flush=True)
    else:
        print(f"Provider: {llm.name}", flush=True)
    for run in range(1, args.runs + 1):
        for q in spec["questions"]:
            timed = TimedLLM(llm)
            packet = facts(store, q["rule"], q["field"], q["date"], known_at)
            user = raw_prompt(store, packet, known_at) if args.prompt == "raw" else prompt(packet)
            rec = {"run": run, **{k: str(v) for k, v in q.items()}, "attempts": [], "error": None}
            try:
                draft = timed.complete(system, user)
                res = gate.check(draft, packet, store)
                rec["attempts"].append({"text": draft, "violations": [vars(v) for v in res.violations]})
                if res.passed:
                    rec["outcome"] = "passed"
                else:
                    fb = "\n".join(f"- {v.detail}" for v in res.violations)
                    draft2 = timed.complete(system, f"{user}\n\nYour last answer was rejected:\n{fb}\n"
                                                    "Answer again, fixing every point.")
                    res2 = gate.check(draft2, packet, store)
                    rec["attempts"].append({"text": draft2, "violations": [vars(v) for v in res2.violations]})
                    rec["outcome"] = "repaired" if res2.passed else "fell_back"
            except Exception as e:  # recorded so a failed call shows in the summary
                rec["error"], rec["outcome"] = f"{type(e).__name__}: {e}"[:300], "error"
            rec["call_ms"] = timed.calls
            data["answers"].append(rec)
            kinds = [v["kind"] for v in rec["attempts"][0]["violations"]] if rec["attempts"] else []
            print(f"run {run} | {q['rule']}.{q['field']} on {q['date']} | {rec['outcome']} | {', '.join(kinds)}",
                  flush=True)
            out.write_text(json.dumps(data, indent=1))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
