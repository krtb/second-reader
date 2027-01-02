"""Generate the offline replays and blank review materials in a new directory."""

import argparse
import subprocess
import sys
from pathlib import Path

from cases import CASES
from cohort import render_cohort
from render import render
from review import inputs, order_queries, prompt, review_order, sheet

ROOT = Path(__file__).resolve().parents[1]


def account_script():
    case = CASES["01"]
    totals = [f"{account} {count}" for account, count in case.expected]
    header = f"""-- Report Integrity Toolkit | SQLite | Use a new, empty in-memory database.
-- Show one row per active account, even when the order count is zero.
-- The expected rows are {', '.join(totals[:-1])} and {totals[-1]}. C is inactive.
-- All data is synthetic. The temporary tables disappear when you disconnect."""
    setup = inputs(case).replace("CREATE TABLE ", "CREATE TEMP TABLE ")
    queries = [f"-- {i}. {name}\n{sql.rstrip(';')};"
               for i, (name, sql) in enumerate(order_queries().items(), 1)]
    return "\n\n".join([header, setup, *queries]) + "\n"


def build(output):
    cohort = render_cohort()
    report = render()
    diagnostic = subprocess.check_output(
        [sys.executable, "-I", "-B", ROOT / "score-delivery" / "verify.py"]
    )
    # Never overwrite an existing run or a sheet somebody has filled in.
    output.mkdir()
    (output / "Cohort-Diff.html").write_text(cohort, encoding="utf-8")
    (output / "Report-Replay.html").write_text(report + "\n", encoding="utf-8")
    (output / "Score-delivery.html").write_bytes(diagnostic)
    (output / "account-replay.sql").write_text(account_script(), encoding="utf-8")
    trials = output / "trials"
    trials.mkdir()
    for i, (key, mode) in enumerate(review_order(), 1):
        text = prompt(CASES[key], mode)
        (trials / f"{i:02}.txt").write_text(text + "\n", encoding="utf-8")
    with (trials / "decisions.csv").open("w", encoding="utf-8", newline="") as stream:
        sheet(stream)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory for this build")
    destination = parser.parse_args().output
    try:
        build(destination)
    except OSError as exc:
        parser.error(str(exc))
    print(f"Built three offline pages, standalone SQL and blank trials in {destination}")
