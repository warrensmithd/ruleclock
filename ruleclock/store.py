"""Store: each rule as dated versions, in SQLite.

Only a final notice changes what is in force. Proposed and provisional notices are
kept as pending. A policy statement is recorded but changes nothing.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import date

from .dates import describe
from .notices import Notice, load_notices

SCHEMA = """
CREATE TABLE notices (
  id TEXT PRIMARY KEY, rule TEXT, rule_name TEXT, agency TEXT,
  published TEXT, action TEXT, body TEXT, extra TEXT
);
CREATE TABLE effects (
  notice_id TEXT REFERENCES notices(id), rule TEXT, field TEXT, label TEXT,
  text TEXT, expr TEXT
);
"""


class Store:
    def __init__(self, notices: list[Notice] | None = None, path: str = ":memory:"):
        # Read-only after load; MCP runs tools in worker threads, so allow cross-thread reads.
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self._notices: dict[str, Notice] = {}
        for n in notices if notices is not None else load_notices():
            self.add(n)

    def add(self, n: Notice) -> None:
        self._notices[n.id] = n
        self.db.execute("INSERT INTO notices VALUES (?,?,?,?,?,?,?,?)",
                        (n.id, n.rule, n.rule_name, n.agency, n.published.isoformat(),
                         n.action, n.body, json.dumps(n.extra, default=str)))
        for e in n.effects:
            self.db.execute("INSERT INTO effects VALUES (?,?,?,?,?,?)",
                            (n.id, n.rule, e.field, e.label, e.text, json.dumps(describe(e.expr))))

    def notice(self, notice_id: str) -> Notice:
        return self._notices[notice_id]

    def notices(self) -> list[Notice]:
        return list(self._notices.values())

    def rules(self) -> list[dict]:
        rows = self.db.execute(
            "SELECT rule, rule_name, agency, COUNT(*) n FROM notices GROUP BY rule ORDER BY rule").fetchall()
        out = []
        for r in rows:
            fields = [f["field"] for f in self.db.execute(
                "SELECT DISTINCT field FROM effects WHERE rule=? ORDER BY field", (r["rule"],))]
            out.append({"rule": r["rule"], "name": r["rule_name"], "agency": r["agency"],
                        "notices": r["n"], "fields": fields})
        return out

    def effects(self, rule: str, field: str | None = None, known_at: date | None = None) -> list[dict]:
        """Effects on a rule, oldest first, limited to notices published by known_at."""
        q = ("SELECT e.*, n.published, n.action FROM effects e JOIN notices n ON n.id = e.notice_id "
             "WHERE e.rule = ?")
        args: list = [rule]
        if field:
            q += " AND e.field = ?"
            args.append(field)
        if known_at:
            q += " AND n.published <= ?"
            args.append(known_at.isoformat())
        q += " ORDER BY n.published, n.id"
        return [dict(r) for r in self.db.execute(q, args)]

    def policies(self, rule: str, known_at: date | None = None) -> list[Notice]:
        return [n for n in self._notices.values()
                if n.rule == rule and n.action == "policy" and (not known_at or n.published <= known_at)]
