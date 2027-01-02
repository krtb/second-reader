"""Run with python3 verify.py. Only the local, fictional SQLite fixture is loaded."""
import html
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SETUP = (ROOT / "fixture.sql").read_text(encoding="utf8")
SQL = (ROOT / "report.sql").read_text(encoding="utf8")
# Day 1 score, day 2 score, stored, last change, visible, inspected, first finding.
EXPECTED = {
    "A": (72, 72, 72, 1, 72, 1, "Values agree"),
    "B": (48, None, 48, 1, 48, 1, "Retained value"),
    "C": (33, None, 33, 1, 33, 1, "No current score"),
    "D": (42, 86, 42, 1, 42, 1, "Stored value differs"),
    "E": (None, 64, 64, 2, None, 1, "Screen blank"),
    "F": (None, 0, 0, 2, 0, 1, "Values agree"),
    "G": (None, 78, 78, 2, None, 0, "Screen unchecked"),
    "H": (None, 22, None, None, None, 0, "Identity unconfirmed"),
    "I": (None, 19, None, None, None, 1, "No stored score"),
}

# Each control changes a fresh copy and leaves the other eight accounts intact.
CONTROLS = [
    ("UPDATE screen SET score=63 WHERE account='E'",
     "E", (None, 64, 64, 2, 63, 1, "Screen differs")),
    ("UPDATE screen SET score=64 WHERE account='E'",
     "E", (None, 64, 64, 2, 64, 1, "Values agree")),
    ("DELETE FROM screen WHERE account='A'",
     "A", (72, 72, 72, 1, None, None, "Screen unchecked")),
    ("DELETE FROM destination WHERE account='B'; DELETE FROM screen WHERE account='B'",
     "B", (48, None, None, None, None, None, "Out of scope")),
    ("UPDATE destination SET last_change=2 WHERE account='D'",
     "D", (42, 86, 42, 2, 42, 1, "Stored value differs")),
]

# Select guidance from the observed finding, independent of account identity.
CHECK = {
    "Values agree": "The values match. Check the run log if you need proof of delivery.",
    "Retained value": "Check the retention rule before clearing a score on an excluded account.",
    "Out of scope": "Confirm the exclusion rule before expecting a score.",
    "Identity unconfirmed": "Establish which destination record belongs to this account.",
    "No current score": "Check the source run for this account and reporting day.",
    "No stored score": "Inspect the delivery receipt. A score exists at the source.",
    "Stored value differs": "Compare the source version with the destination update and its timing.",
    "Screen unchecked": "Get a screen observation before declaring the result visible.",
    "Screen blank": "Inspect the field the screen reads and what the viewer can see.",
    "Screen differs": "Check which record and version the screen loaded.",
}


def replay(change=""):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SETUP)
        if change:
            db.executescript(change)
        db.execute("PRAGMA query_only=ON")
        return db.execute(SQL, {"day": 2}).fetchall()


def checked_rows(change="", expected=EXPECTED):
    rows = replay(change)
    wanted = [(account, *values) for account, values in expected.items()]
    if len(rows) != len(wanted):
        raise ValueError(f"{change or 'Day 2'} expected {len(wanted)} rows, received {len(rows)}")
    for target, actual in zip(wanted, rows, strict=True):
        if actual != target:
            raise ValueError(f"{change or 'Day 2'} expected {target}, received {actual}")
    return rows


def check():
    rows = checked_rows()
    for change, account, values in CONTROLS:
        checked_rows(change, {**EXPECTED, account: values})
    return rows


def page(rows):
    cards = []
    for name, prior, score, saved, changed, visible, seen, result in rows:
        values = [score, saved, visible]
        labels = ["Computed today", "In destination", "On screen"]
        if seen != 1:
            values[2] = "Unseen"
        cells = "".join(f"<div>{k}<b>{'Blank' if v is None else html.escape(str(v))}</b></div>"
                        for k, v in zip(labels, values))
        stamp = "No stored date" if changed is None else f"Last change on day {changed}"
        history = "No score on day 1" if prior is None else f"Day 1 score was {prior}"
        cards.append(f'<article><h2>Account {name} <small>{result}</small></h2><section>{cells}</section>'
                     f'<aside>{history} · {stamp}</aside><p>{CHECK[result]}</p></article>')
    return """<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1"><title>Report Integrity Toolkit | Score delivery</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f4f6fd;color:#15213c;font:16px/1.5 system-ui}
main{width:min(1100px,93%);margin:36px auto}header{color:#2a4acc;font-weight:720}h1{line-height:1.14;margin:16px 0;font-size:clamp(29px,4vw,42px)}
p{max-width:75ch}summary{cursor:pointer}h2{font-size:17px;margin:0 0 14px}small{display:block;color:#304cbc}
article{padding:19px;background:white;border:1px solid #dce2f3;border-radius:14px}
article p{font-size:15px;margin-bottom:0}aside{font-size:13px;color:#52627b;margin-top:8px}
section{display:grid;grid-template-columns:repeat(3,1fr);gap:3px;text-align:center;font-size:12px}
section div{background:#eef3ff;padding:8px 2px;border-radius:6px;display:flex;flex-direction:column;justify-content:space-between}
b{display:block;font-size:18px;margin-top:4px}footer{padding:16px 0}figure{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:12px;margin:24px 0}
</style><main><header>Report Integrity Toolkit &nbsp; / &nbsp; Synthetic data &nbsp; / &nbsp; Day 2</header>
<h1>Is yesterday’s score still right?</h1>
<p>A customer sees an old date. Compare accounts A and D. Both stored values last changed on day 1. Only one stored value disagrees with today's calculation.</p>
<p>Each card shows the first discrepancy to investigate. An old change date alone cannot tell us whether the score ran today. A matching number cannot prove a successful sync. Zero is a valid score. Blank means no value. Unseen means nobody checked the screen.</p>
<figure>""" + "".join(cards) + f"""</figure>
<footer>SQLite replay · {len(rows)} fictional accounts and {len(CONTROLS)} additional checks passed. This describes a sample system. No live data was queried.</footer></main></html>"""


if __name__ == "__main__":
    print(page(check()))
