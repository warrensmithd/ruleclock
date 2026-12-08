# Notes for coding agents

- Product rule above all: a rule has a start date. The model may explain it, never move it. Any change must keep `tests/` green, especially the gate tests.
- Dates, statuses and citations come from code reading the notices, never from the model.
- A notice's status (final, proposed, provisional, policy) comes from its metadata, never from its wording or from the model.
- Only a final notice changes what is in force. Proposed and provisional notices are pending until a final notice adopts them.
- Every gate violation must name the exact text that is wrong and the fact it contradicts.
- All notices in `notices/` are fictional. Keep agencies, rules and companies invented.
- Use `RULECLOCK_PROVIDER=mock` for tests. Never commit `.env` or keys.
- Run `pytest` before every commit.
