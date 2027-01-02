"""Build the offline practice page from actual SQLite results."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from cases import CASES
from review import (CHECKLIST, FIXTURE, count_examples, order_queries, patch,
                    prompt, review_order, run)

HERE = Path(__file__).resolve().parent


def page_data():
    cases = []
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(FIXTURE)
        db.execute("PRAGMA query_only=ON")
        for key, case in CASES.items():
            verdict, rows = run(case)
            tables = []
            for name in case.tables:
                cursor = db.execute(f"SELECT * FROM {name} ORDER BY rowid")
                tables.append(dict(name=name, fields=[c[0] for c in cursor.description],
                                   rows=cursor.fetchall()))
            cases.append(dict(
                key=key, title=case.title, rule=case.requirement, patch=patch(case),
                fields=[c[0] for c in db.execute(case.original).description],
                tables=tables, expected=case.expected, actual=rows, verdict=verdict,
                explanation=case.explanation, impact=case.impact, follow=case.follow_up,
            ))
        grouped = db.execute(
            "WITH totals AS (SELECT account_id, COUNT(*) n FROM orders GROUP BY account_id) "
            "SELECT a.id,t.n FROM accounts a LEFT JOIN totals t ON t.account_id=a.id "
            "WHERE a.active=1 ORDER BY a.id"
        ).fetchall()
        joined = db.execute(
            "SELECT a.id, o.id FROM accounts a LEFT JOIN orders o "
            "ON o.account_id = a.id WHERE a.active=1 ORDER BY a.id,o.id"
        ).fetchall()
    return dict(
        cases=cases, joined=joined, grouped=grouped, outputs=list(count_examples().values()),
        sql=list(order_queries().values()),
        checklist=CHECKLIST, trials=[
            dict(key=key, mode=mode, prompt=prompt(CASES[key], mode))
            for key, mode in review_order()
        ],
    )


def render():
    data = json.dumps(page_data(), ensure_ascii=False).replace("<", r"\u003c")
    template = (HERE / "view.html").read_text(encoding="utf-8")
    return template.replace("/*DATA*/null", data)


if __name__ == "__main__":
    print(render())
