"""Check the files a reader or reviewer actually receives."""

import csv
import json
import runpy
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from build import build
from cases import CASES
from review import FIELDS, count_examples, prompt, review_order, score


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.output = Path(temp.name) / "offline"
        build(cls.output)
        script = Path(__file__).resolve().parents[1] / "score-delivery/verify.py"
        cls.verifier = runpy.run_path(str(script))
        page = (cls.output / "Cohort-Diff.html").read_text(encoding="utf-8")
        cls.cohort, _ = json.JSONDecoder().raw_decode(page.split("const data = ", 1)[1])

    def test_replay_uses_sqlite_results(self):
        page = (self.output / "Report-Replay.html").read_text(encoding="utf-8")
        data, _ = json.JSONDecoder().raw_decode(page.split("const data=", 1)[1])
        self.assertEqual([case["key"] for case in data["cases"]], list(CASES))
        self.assertEqual(data["trials"], [
            dict(key=k, mode=m, prompt=prompt(CASES[k], m)) for k, m in review_order()
        ])
        with closing(sqlite3.connect(":memory:")) as db:
            script = (self.output / "account-replay.sql").read_text(encoding="utf-8")
            results = []
            statement = ""
            for line in script.splitlines(keepends=True):
                statement += line
                if sqlite3.complete_statement(statement):
                    cursor = db.execute(statement)
                    if cursor.description:
                        results.append(cursor.fetchall())
                    statement = ""
            self.assertFalse(statement.strip())
            self.assertEqual(results, [list(rows) for rows in count_examples().values()])
            self.assertEqual(results, [db.execute(sql).fetchall() for sql in data["sql"]])
            self.assertEqual(data["outputs"], [[list(row) for row in rows] for rows in results])

    def test_score_history_distinguishes_a_stable_score_from_a_stale_one(self):
        page = (self.output / "Score-delivery.html").read_text(encoding="utf-8")
        cards = page.split("<article>")[1:]
        for index, prior, today, stored in [(0, 72, 72, 72), (3, 42, 86, 42)]:
            card = cards[index]
            self.assertIn(f"Day 1 score was {prior} · Last change on day 1", card)
            self.assertIn(f"Computed today<b>{today}</b>", card)
            self.assertIn(f"In destination<b>{stored}</b>", card)
            self.assertIn(f"On screen<b>{stored}</b>", card)

    def test_diagnostic_keeps_zero_blank_and_unseen_distinct(self):
        page = (self.output / "Score-delivery.html").read_text(encoding="utf-8")
        cards = page.split("<article>")[1:]
        self.assertEqual(len(cards), 9)
        self.assertIn("On screen<b>Blank</b>", cards[4])
        self.assertEqual(cards[5].count("<b>0</b>"), 3)
        self.assertIn("On screen<b>Unseen</b>", cards[6])

    def test_score_repair_must_reach_the_screen(self):
        stored = "UPDATE destination SET score=86, last_change=2 WHERE account='D';"
        visible = "UPDATE screen SET score=86 WHERE account='D';"
        for change, screen, finding in [
            (stored, 42, "Screen differs"),
            (stored + visible, 86, "Values agree"),
        ]:
            with self.subTest(finding=finding):
                expected = {**self.verifier["EXPECTED"], "D": (42, 86, 86, 2, screen, 1, finding)}
                self.verifier["checked_rows"](change, expected)

    def test_guidance_for_every_finding_after_a_change(self):
        verifier = self.verifier
        # Exercise the other five findings on a normally healthy account.
        changes = [
            ("UPDATE expected SET eligible=0 WHERE account='A'", "Retained value"),
            ("UPDATE expected SET mapped=0 WHERE account='A'", "Identity unconfirmed"),
            ("DELETE FROM scores WHERE account='A' AND day=2", "No current score"),
            ("DELETE FROM destination WHERE account='A'", "No stored score"),
            ("UPDATE screen SET score=NULL WHERE account='A'", "Screen blank"),
        ]
        findings = {expected[-1] for _, _, expected in verifier["CONTROLS"]}
        for sql, finding in changes:
            with self.subTest(finding=finding):
                rows = verifier["replay"](sql)
                account = next(row for row in rows if row[0] == "A")
                self.assertEqual(account[-1], finding)
                self.assertIn(verifier["CHECK"][finding], verifier["page"]([account]))
                findings.add(finding)
        self.assertEqual(findings, set(verifier["CHECK"]))

    def test_guidance_changes_with_the_finding(self):
        verifier = self.verifier
        for change, account, expected in verifier["CONTROLS"]:
            with self.subTest(change=change):
                rows = verifier["replay"](change)
                row = next(r for r in rows if r[0] == account)
                self.assertEqual(row[1:], expected)
                card = verifier["page"]([row])
                self.assertIn(verifier["CHECK"][expected[-1]], card)

    def test_cohort_default_is_the_standalone_script(self):
        data = self.cohort
        script = Path(__file__).with_name("reconcile.sql").read_text(encoding="utf-8")
        baseline = data["scenarios"]["0,0,0,0"]
        self.assertEqual(baseline["edit"], "")
        self.assertEqual(data["setup"] + data["results"], script)
        self.assertEqual(baseline["counts"]["raw_rows"], 1347)
        self.assertEqual(baseline["counts"]["warehouse_users"], 1200)
        self.assertEqual(data["snapshots"][baseline["differences"]], [])

    def test_cohort_settings_preserve_user_day_grain(self):
        data = self.cohort
        self.assertEqual(list(data["options"]), ["window", "batch", "ids", "activity"])
        self.assertEqual(len(data["scenarios"]), 72)
        for key, case in data["scenarios"].items():
            with self.subTest(settings=key):
                window, batch, ids, activity = map(int, key.split(","))
                first, end = [(30, 32), (29, 32), (30, 31)][window]
                repeats = [92, 0, 184][batch]
                raw = data["snapshots"][case["warehouse"]]
                self.assertEqual(len(raw), 1255 + repeats + activity)
                days = {(user, day) for user, day in raw}
                self.assertEqual(len(days), 1255 + activity)
                self.assertEqual((1, 30) in days, bool(activity))
                inside = [(u, d) for u, d in days if first <= d < end]
                users = {u for u, _ in inside}
                dashboard = set(range(1, 1201))
                if ids in (1, 2):
                    dashboard.remove(1)
                if ids in (1, 3):
                    dashboard.add(9000)
                self.assertEqual(data["snapshots"][case["active"]], [[u] for u in sorted(users)])
                self.assertEqual(data["snapshots"][case["dashboard"]], [[u] for u in sorted(dashboard)])
                self.assertEqual(case["counts"], dict(
                    raw_rows=len(raw), repeats=repeats, outside_window=len(days) - len(inside),
                    extra_active_days=len(inside) - len(users), warehouse_users=len(users),
                    dashboard_users=len(dashboard), warehouse_only=len(users - dashboard),
                    dashboard_only=len(dashboard - users),
                ))
                expected = [[u, "warehouse only" if u in users else "dashboard only"]
                            for u in sorted(users ^ dashboard)]
                self.assertEqual(data["snapshots"][case["differences"]], expected)

    def test_cohort_export_reproduces_results(self):
        data = self.cohort
        for key, case in data["scenarios"].items():
            with self.subTest(settings=key), closing(sqlite3.connect(":memory:")) as db:
                db.executescript(data["setup"] + case["edit"])
                # The final two result sets must agree with the browser's copy.
                queries = [q for q in data["results"].split(";") if q.strip()]
                summary, differences = queries
                db.row_factory = sqlite3.Row
                self.assertEqual(dict(db.execute(summary).fetchone()), case["counts"])
                self.assertEqual([list(r) for r in db.execute(differences)],
                                 data["snapshots"][case["differences"]])

    def test_numbered_prompts_and_open_sheet(self):
        trials = self.output / "trials"
        files = sorted(trials.glob("*.txt"))
        self.assertEqual(len(files), 12)
        for i, (key, mode) in enumerate(review_order(), 1):
            text = (trials / f"{i:02}.txt").read_text(encoding="utf-8")
            self.assertEqual(text, prompt(CASES[key], mode) + "\n")
        with (trials / "decisions.csv").open(encoding="utf-8", newline="") as stream:
            self.assertEqual(list(csv.reader(stream)), [
                list(FIELDS), *[[k, m, "OPEN", "OPEN"] for k, m in review_order()]
            ])
            stream.seek(0)
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                score(stream)

    def test_repeatable_build_never_replaces_a_run(self):
        second = self.output.with_name("second")
        build(second)

        def files(root):
            return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}

        self.assertEqual(files(self.output), files(second))
        with self.assertRaises(FileExistsError):
            build(second)
