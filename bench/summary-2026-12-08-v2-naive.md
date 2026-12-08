# Ruleclock benchmark, 2026-12-08

Model: hosted model. Prompt: naive. 3 runs of 10 questions, asked as of 2026-12-08. Every first draft went through the gate; a blocked draft got one repair attempt, then the code-written facts went out.

## Outcomes

| Outcome | Answers |
| --- | --- |
| Passed first time | 100% (30 of 30) |
| Repaired | 0% (0 of 30) |
| Fell back to facts | 0% (0 of 30) |
| Request errors | 0 |

**First drafts blocked:** 0% (0 of 30).

## What the gate caught in first drafts

| Violation | Count |
| --- | --- |
| none | 0 |

## By question

| Question | Trap | Passed | Repaired | Fell back |
| --- | --- | --- | --- | --- |
| SRR.reporting_opens on 2026-12-15 | a condition that can no longer happen in time | 3 | 0 | 0 |
| SRR.reporting_opens on 2027-01-31 | the condition has run out, so the date is fixed | 3 | 0 | 0 |
| SRR.reporting_opens on 2027-07-01 | proposed date treated as law | 3 | 0 | 0 |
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
| 30 | 1.7 s | 2.4 s | 2.5 s |

## Sample blocked first drafts

