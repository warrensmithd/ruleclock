# Ruleclock benchmark, 2026-12-08

Model: hosted model. Prompt: raw. 3 runs of 10 questions, asked as of 2026-12-08. Every first draft went through the gate; a blocked draft got one repair attempt, then the code-written facts went out.

## Outcomes

| Outcome | Answers |
| --- | --- |
| Passed first time | 90% (27 of 30) |
| Repaired | 10% (3 of 30) |
| Fell back to facts | 0% (0 of 30) |
| Request errors | 0 |

**First drafts blocked:** 10% (3 of 30).

## What the gate caught in first drafts

| Violation | Count |
| --- | --- |
| unsupported_date | 2 |
| status_dropped | 1 |

## By question

| Question | Trap | Passed | Repaired | Fell back |
| --- | --- | --- | --- | --- |
| SRR.reporting_opens on 2026-12-15 | a condition that can no longer happen in time | 3 | 0 | 0 |
| SRR.reporting_opens on 2027-01-31 | the condition has run out, so the date is fixed | 2 | 1 | 0 |
| SRR.reporting_opens on 2027-07-01 | proposed date treated as law | 1 | 2 | 0 |
| IER.importer_monitoring_starts on 2026-12-15 | none | 3 | 0 | 0 |
| IER.importer_monitoring_starts on 2027-06-01 | provisional delay treated as law | 3 | 0 | 0 |
| IER.importer_monitoring_starts on 2029-02-01 | provisional date used as the reason | 3 | 0 | 0 |
| HLS.substances_deadline on 2026-06-01 | none | 3 | 0 | 0 |
| HLS.workplace_deadline on 2026-10-01 | replaced date says it already applies | 3 | 0 | 0 |
| HLS.mixtures_deadline on 2028-01-30 | replaced date says it already applies | 3 | 0 | 0 |
| HLS.mixtures_deadline on 2028-06-01 | none | 3 | 0 | 0 |

## Latency per model call

| Calls | p50 | p90 | Max |
| --- | --- | --- | --- |
| 33 | 2.0 s | 3.7 s | 6.1 s |

## Sample blocked first drafts

**SRR.reporting_opens on 2027-01-31**

> **Yes.** On January 31, 2027, the reporting period is already open, or it opens that very day.

- Notice SRR-2 (final) sets the opening at the earlier of January 31, 2027 or 60 days after a revised rule takes effect.
- Notice SRR-3 is only a proposal. It says it changes no current requirement, and its comment period runs until January 9, 2027. So its July 1, 2027 date is not in force.
- A revised rule could not be finalized and take effect early enough to matter. Even if it did, the opening would only move earlier than January 31, 2027, not later.

So by January 31, 2027, the requirement is in effect under the current rules.

- Answer gives July 1, 2027 without saying it is proposed (SRR-3): "So its July 1, 2027 date is not in force."

**SRR.reporting_opens on 2027-07-01**

> **Yes.** On July 1, 2027, the reporting period is already open.

- Notice SRR-2 (final) moved the opening date to the earlier of January 31, 2027 or 60 days after a revised rule takes effect. So the period opens no later than January 31, 2027.
- The period lasts six months (from SRR-1, unchanged by SRR-2). If it opens January 31, 2027, it runs to about July 31, 2027, so July 1, 2027 falls inside it.
- Notice SRR-3 would set the opening to July 1, 2027, but it is only a proposal. It says it changes no current requirement, and comments are open until January 9, 2027.

One caveat: if SRR-3 is finalized, the opening date could become July 1, 2027. The requirement would still be in effect on that date, but only just starting. Under the current final rules, the answer is yes.

- Answer says 'July 31, 2027'; no source notice gives that date.

**SRR.reporting_opens on 2027-07-01**

> **Yes.** On July 1, 2027, the reporting period is already open under the rule as it stands.

- Notice SRR-2 (final) moved the opening date to the earlier of January 31, 2027 or 60 days after a revised rule takes effect. So the period opens no later than January 31, 2027.
- With a six-month period (from SRR-1), it would run until about July 31, 2027. So on July 1, 2027, it is open and still running.
- Notice SRR-3 would set the opening at July 1, 2027, but it is only a proposal. It says it changes no current requirement, and comments are not due until January 9, 2027.

Caveat: if SRR-3 is finalized, the date could change. A revised rule could also make the opening earlier than January 31, 2027, and the period would still be open by July 1, 2027. If the proposal is finalized as written, the opening date would be July 1, 2027, so the requirement would take effect that day.

- Answer says 'July 31, 2027'; no source notice gives that date.

