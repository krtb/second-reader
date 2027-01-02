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

    def test_guidance_changes_with_the_finding(self):
        verifier = runpy.run_path(str(Path(__file__).resolve().parents[1] / "score-delivery/verify.py"))
        for change, account, expected in verifier["CONTROLS"]:
            with self.subTest(change=change):
                rows = verifier["replay"](change)
                row = next(r for r in rows if r[0] == account)
                self.assertEqual(row[1:], expected)
                card = verifier["page"]([row])
                self.assertIn(verifier["CHECK"][expected[-1]], card)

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
