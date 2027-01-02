"""Build a self-contained cohort explorer from the standalone SQLite example."""

import json
import sqlite3
from contextlib import closing
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Option order sets the defaults. Each SQL fragment runs against a fresh fixture.
OPTIONS = {
    "window": {
        "Days 30–31": "",
        "Days 29–31": "UPDATE report_window SET first_day = 29;",
        "Day 30 only": "UPDATE report_window SET end_exclusive = 31;",
    },
    "batch": {
        "One replay · 92 rows": "",
        "No replays": (
            "DELETE FROM warehouse WHERE rowid NOT IN\n"
            "  (SELECT MIN(rowid) FROM warehouse GROUP BY user_id, day_no);"
        ),
        "Two replays · 184 rows": (
            "INSERT INTO warehouse SELECT DISTINCT user_id, day_no\n"
            "FROM warehouse WHERE user_id <= 92;"
        ),
    },
    "ids": {
        "Original IDs": "",
        "Replace 1 with 9000": "UPDATE dashboard SET user_id = 9000 WHERE user_id = 1;",
        "Remove 1": "DELETE FROM dashboard WHERE user_id = 1;",
        "Add 9000": "INSERT INTO dashboard VALUES (9000);",
    },
    "activity": {
        "One day": "",
        "Both days": "INSERT INTO warehouse VALUES (1, 30);",
    },
}


def page_data():
    script = (HERE / "reconcile.sql").read_text(encoding="utf-8")
    setup, marker, queries = script.partition("-- Show results\n")
    if not marker:
        raise ValueError("Missing results section in reconcile.sql")

    # Many scenarios share identical source rows. Store each snapshot only once.
    snapshots = {}

    def snapshot(db, sql):
        rows = tuple(db.execute(sql))
        return snapshots.setdefault(rows, len(snapshots))

    scenarios = {}
    for selection in product(*(enumerate(group.values()) for group in OPTIONS.values())):
        indices, changes = zip(*selection)
        edit = "\n".join(filter(None, changes))
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(setup + edit)
            db.execute("PRAGMA query_only=ON")
            result = db.execute("SELECT * FROM reconciliation")
            counts = dict(zip((c[0] for c in result.description), result.fetchone(), strict=True))
            scenarios[",".join(map(str, indices))] = dict(
                edit=edit,
                counts=counts,
                differences=snapshot(db, "SELECT * FROM differences ORDER BY user_id"),
                warehouse=snapshot(db, "SELECT * FROM warehouse ORDER BY user_id, day_no"),
                active=snapshot(db, "SELECT user_id FROM active_users ORDER BY user_id"),
                dashboard=snapshot(db, "SELECT user_id FROM dashboard ORDER BY user_id"),
            )
    return dict(setup=setup, results=marker + queries, scenarios=scenarios,
                options={name: list(group) for name, group in OPTIONS.items()},
                snapshots=list(snapshots))


def render_cohort():
    data = json.dumps(page_data(), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    template = (HERE / "cohort.html").read_text(encoding="utf-8")
    return template.replace("/*DATA*/null", data)
