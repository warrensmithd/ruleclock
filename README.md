# Ruleclock

Regulatory dates as data. A model explains a rule in plain English; code decides when it applies. **A rule has a start date. The model may explain it, never move it.**

Regulations rarely say "July 1". They say "the earlier of January 31, 2027 or 60 days after the effective date of a revised rule", and they get delayed, proposed, provisionally agreed and replaced. A language model summarizing that will often turn a ceiling into a fixed date, treat a proposal as law, or keep quoting a date that was replaced. Ruleclock keeps every date in a store, computes the answer in code, and checks the model's wording before it goes out.

All notices in `notices/` are fictional. Agencies, rules and dates are invented, though the patterns come from real rulemaking.

## What the demo shows

Ask whether a requirement applies on a date. Ruleclock builds a facts packet in code, asks the model to explain it, and runs the reply through a gate. A reply that moves a date, drops a condition or hides a status is sent back once with the reasons. If the repair fails, the code-written facts go out instead.

```text
$ ruleclock ask SRR reporting_opens --on 2027-01-31 --known-at 2026-12-08 --simulate collapse
Attempt 1 blocked:
  - Answer drops the condition '60 days after the effective date of a revised rule'. The rule says:
    the earlier of January 31, 2027 or 60 days after the effective date of a revised rule.
  - Answer states January 31, 2027 as a fixed date in: "Substance Reporting Rule, reporting period
    opens: January 31, 2027". It is only the latest possible date.

[repair] Substance Reporting Rule, reporting period opens: the earlier of January 31, 2027 or 60 days
after the effective date of a revised rule (SRR-2, final), so no later than January 31, 2027. On
January 31, 2027, it applies. This replaced the previous date of July 1, 2026 (SRR-1). A proposed
change (SRR-3) would set July 1, 2027, but it is not in force.
```

`--simulate` forces the mistakes real models make on the first draft: `collapse`, `promote`, `stale`, `invent`, or `stubborn` (which also fails the repair, so the facts go out).

## The demo page

```bash
pip install -e ".[dev,web]"            # add ,anthropic for a live model
uvicorn ruleclock.server:app --reload
# open http://localhost:8000
```

Pick a scenario, or ask your own question. The page shows the three steps side by side: what code worked out, every draft the model wrote and what the gate stopped, and the answer that went out. You can also:

- **Add your own notice.** Invent a rule, or add a delay, proposal or provisional deal to an existing one. Ingest checks it the same way as the built-in notices: the date wording must appear in the notice text. Your notices stay in your browser and are sent with each question; the server stores nothing.
- **Write an answer yourself** and let the gate check it.

With `RULECLOCK_PROVIDER=mock` the model always answers correctly, so use "Force a model mistake" to watch the gate work. With a live model the drafts are real, and each question costs a model call or two on your key.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"                 # add ,anthropic or ,openai for a real model; ,mcp for the server
cp .env.example .env                    # set RULECLOCK_PROVIDER and your key
set -a && source .env && set +a

ruleclock rules
ruleclock history SRR
ruleclock ask IER importer_monitoring_starts --on 2027-06-01
pytest
```

`RULECLOCK_PROVIDER=mock` runs offline. The mock writes the facts back in plain sentences; use it for tests, not for judging how a real model behaves.

## Talk to it from Claude Desktop

```bash
pip install -e ".[mcp]"
```

Add this to Claude Desktop's MCP config, with the path to your clone:

```json
{
  "mcpServers": {
    "ruleclock": {
      "command": "python",
      "args": ["-m", "ruleclock.mcp_server"],
      "cwd": "/path/to/ruleclock"
    }
  }
}
```

Then ask: "Does importer monitoring under the Import Emissions Rule apply on June 1, 2027?"

The client's model writes the final reply, outside Ruleclock's control. So the server returns answers the gate has already checked, and exposes the gate as a tool: `verify_answer` lets the client check its own draft before replying.

| Tool | What it does |
| --- | --- |
| `list_rules` | Rules and the dated fields their notices set |
| `rule_history` | Every notice that changed a rule, with its status |
| `check_date` | Does a requirement apply on a date? A gate-checked answer plus its facts |
| `verify_answer` | Checks a drafted reply and lists every violation |

## Benchmark a real model

```bash
pip install -e ".[dev,anthropic]"       # or ,openai
cp .env.example .env                    # RULECLOCK_PROVIDER=anthropic plus your key
set -a && source .env && set +a
python bench/run.py --runs 3
python bench/summarize.py bench/results-<date>.json
python bench/run.py --runs 3 --prompt naive          # computed facts, but no rules about dates in the prompt
python bench/run.py --runs 3 --prompt raw            # no computed facts: the model reads the notices itself
python bench/rescore.py bench/results-<date>.json    # re-check recorded drafts after a gate change, no model calls
```

`bench/questions.yaml` holds 10 questions, each built to invite one mistake: a ceiling stated as a fixed date, a proposal treated as law, a replaced date still in use. Every question is asked as of December 8, 2026, so results stay comparable. The summary reports how many first drafts the gate blocked, what it caught, how many were repaired and how many fell back to the code-written facts. Results name no vendor.

## How an answer is made

1. **Ingest.** Each notice is Markdown with front matter: rule, status, publication date and the effects it states. Ingest refuses a notice whose stated effect is not written, word for word, in its own text.
2. **Store.** Each rule is kept as dated versions in SQLite. Only a final notice changes what is in force. Proposed and provisional notices stay pending; a policy statement changes nothing.
3. **Compute.** Code parses each date expression (a date, "N days after" an event, "the earlier of" or "the later of") and works out what applies on the asked day, including when part of the rule still waits on an event.
4. **Explain.** The model gets the facts packet and writes three sentences or fewer.
5. **Gate.** Deterministic checks: no date the sources lack, the date in force is stated, "the earlier of" keeps both terms and isn't stated as fixed, a pending change always carries its status, a replaced date appears only as history, and any quotation matches a notice.
6. **Repair or fall back.** One retry with the violations as feedback, then the code-written facts.

## Layout

| Path | Purpose |
| --- | --- |
| `notices/` | Fictional notices: a delay with "the earlier of", a proposal, a provisional deal, an extension and a policy statement |
| `ruleclock/notices.py` | Ingest and provenance check |
| `ruleclock/dates.py` | Date expressions: parse and evaluate |
| `ruleclock/store.py` | SQLite store of notices and effects |
| `ruleclock/query.py` | The as-of query and the facts packet |
| `ruleclock/gate.py` | Gate checks and the code-written fallback |
| `ruleclock/pipeline.py` | Prompt, gate, repair loop and simulated mistakes |
| `ruleclock/mcp_server.py` | MCP tools |
| `ruleclock/cli.py` | Command line |
| `ruleclock/server.py` | Demo API: ask, check a notice, check your own answer |
| `ruleclock/static/index.html` | Demo page |

## Guardrails

- Dates, statuses and citations come from code reading the notices, never from the model.
- A notice's status comes from its metadata, never from its wording.
- Every violation names the exact words that are wrong and the fact they contradict.

## Next

- Ingest live notices from a public rulemaking API, keeping the same provenance check
- Recorded runs against hosted models, with the share of first drafts the gate blocks
- Events: record when a "revised rule" takes effect, so open conditions resolve on their own

## Run it on claude.ai, no server

`python web/build_artifact.py` writes `web/dist/index.html`: the demo page with the `ruleclock`
package and the notices bundled inside. Published as a claude.ai artifact, it loads Pyodide
(Python in WebAssembly) and runs `ruleclock/api.py`, the same code the tests and the benchmark run.
Drafts come from Claude on the viewer's own account through the artifact's `sample` capability,
so there is no API key and no bill to you. Viewers need a Claude account.
