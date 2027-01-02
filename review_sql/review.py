"""Reproduce the SQL changes or run a paired review with any reviewer."""

import argparse
import csv
import difflib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from cases import CASES

HERE = Path(__file__).resolve().parent
FIXTURE = (HERE / "fixture.sql").read_text(encoding="utf-8")
REPAIR = (HERE / "account_orders.sql").read_text(encoding="utf-8")
MODES = ("plain", "checklist")
FIELDS = ("case", "mode", "verdict", "reason")
CHECKLIST = """Check these questions before deciding.
1. What does one row represent? Who must remain when nothing matches?
2. Can a join, retry or repeated identifier multiply rows?
3. Do missing values, filters and boundary dates change who is included?
4. Is the unit being evaluated independent where the requirement needs it?
5. Which example could disprove the change? What result should it give?"""


def patch(case):
    return "\n".join(difflib.unified_diff(
        case.original.splitlines(), case.proposed.splitlines(),
        fromfile="original.sql", tofile="proposed.sql", n=99, lineterm=""
    ))


def inputs(case):
    # fixture.sql keeps one statement per line so prompts include only relevant tables.
    return "\n".join(line for line in FIXTURE.splitlines()
                     if any(line.startswith((f"CREATE TABLE {t} ", f"INSERT INTO {t} "))
                            for t in case.tables))


def prompt(case, mode):
    if mode not in MODES:
        raise ValueError("Expected plain or checklist")
    blocks = ["Review this proposed SQLite change against the stated requirement. "
              "Consider all valid inputs, including the sample below.",
              case.requirement, inputs(case), patch(case)]
    if mode == "checklist":
        blocks.append(CHECKLIST)
    blocks.append("Return PASS if the change preserves the requirement, otherwise FAIL. "
                  "Explain the decision with one concrete example in one sentence.")
    return "\n\n".join(blocks)


def run(case):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(FIXTURE)
        db.execute("PRAGMA query_only=ON")
        original = tuple(db.execute(case.original))
        if original != case.expected:
            raise ValueError(f"Reference mismatch in {case.title}: {original}")
        proposed = tuple(db.execute(case.proposed))
        return "PASS" if proposed == case.expected else "FAIL", proposed


def order_queries():
    case = CASES["01"]
    return {
        "Count order IDs": case.original,
        "Count joined rows": case.proposed,
        "Drop unmatched rows": case.proposed.replace("LEFT JOIN", "INNER JOIN"),
        "Count orders first": REPAIR.strip(),
    }


def count_examples():
    case = CASES["01"]
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(FIXTURE)
        db.execute("PRAGMA query_only=ON")
        results = {name: tuple(db.execute(sql)) for name, sql in order_queries().items()}
        if results["Count orders first"] != case.expected:
            raise ValueError("The proposed repair broke the report")
        return results


def verify():
    for key, case in CASES.items():
        verdict, observed = run(case)
        print(key, verdict, case.title)
        print("   Expected", case.expected)
        print("   Received", observed)
    for title, rows in count_examples().items():
        print(title, rows)


def review_order():
    # Alternate which prompt goes first. Each trial still needs a fresh context.
    for index, key in enumerate(CASES):
        for mode in (MODES if index % 2 == 0 else reversed(MODES)):
            yield key, mode


def sheet(stream):
    writer = csv.writer(stream)
    writer.writerow(FIELDS)
    for key, mode in review_order():
        writer.writerow([key, mode, "OPEN", "OPEN"])


def score(stream):
    reader = csv.DictReader(stream, strict=True)
    if tuple(reader.fieldnames or ()) != FIELDS:
        raise ValueError("Expected " + ",".join(FIELDS))
    results = {}
    expected = set(review_order())
    for row in reader:
        key = (row["case"], row["mode"])
        if None in row or key not in expected or key in results:
            raise ValueError(f"Unknown or duplicate review at line {reader.line_num}")
        reason = (row["reason"] or "").strip()
        if row["verdict"] not in {"PASS", "FAIL"} or not reason or reason == "OPEN":
            raise ValueError(f"Incomplete review at line {reader.line_num}")
        results[key] = row["verdict"]
    if set(results) != expected:
        raise ValueError("Missing paired reviews. No rates computed.")
    truth = {key: run(case)[0] for key, case in CASES.items()}
    bugs = [key for key in truth if truth[key] == "FAIL"]
    clean = [key for key in truth if truth[key] == "PASS"]
    return {mode: {
        "defective_cases": len(bugs),
        "missed_defects": [k for k in bugs if results[k, mode] == "PASS"],
        "correct_cases": len(clean),
        "false_alarms": [k for k in clean if results[k, mode] == "FAIL"],
    } for mode in MODES}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("verify", help="Show expected and actual rows")
    ask = commands.add_parser("prompt", help="Print a blind prompt for one trial")
    ask.add_argument("case", choices=CASES)
    ask.add_argument("mode", choices=MODES)
    commands.add_parser("sheet", help="Print a blank CSV for paired reviews")
    grading = commands.add_parser("score", help="Score completed CSV verdicts")
    grading.add_argument("path", type=Path)
    args = parser.parse_args()
    if args.action == "verify":
        verify()
    elif args.action == "prompt":
        print(prompt(CASES[args.case], args.mode))
    elif args.action == "sheet":
        sheet(sys.stdout)
    else:
        try:
            with args.path.open(encoding="utf-8-sig", newline="") as f:
                print(json.dumps(score(f), indent=2))
        except (OSError, ValueError, csv.Error) as exc:
            parser.error(str(exc))


if __name__ == "__main__":
    main()
