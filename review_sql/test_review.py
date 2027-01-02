import csv
import io
import sqlite3
import unittest
from contextlib import closing
from dataclasses import replace

from cases import CASES
from review import (CHECKLIST, FIELDS, FIXTURE, MODES, REPAIR, count_examples,
                    inputs, patch, prompt, review_order, run, score, sheet)


class ReportTests(unittest.TestCase):
    def test_contracts_and_negative_controls(self):
        expected = {"01": "FAIL", "02": "PASS", "03": "PASS",
                    "04": "FAIL", "05": "FAIL", "06": "PASS"}
        self.assertEqual({k: run(c)[0] for k, c in CASES.items()}, expected)

    def test_broken_reference_stops_the_review(self):
        case = CASES["01"]
        with self.assertRaisesRegex(ValueError, "Reference mismatch"):
            run(replace(case, original=case.proposed))

    def test_count_is_not_the_join(self):
        rows = count_examples()
        self.assertEqual(rows["Count joined rows"], (("A", 2), ("B", 1), ("D", 1)))
        self.assertEqual(rows["Drop unmatched rows"], (("A", 2), ("D", 1)))
        self.assertEqual(rows["Count orders first"], (("A", 2), ("B", 0), ("D", 1)))

    def test_repair_handles_empty_tables_and_repeated_orders(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(FIXTURE)
            db.execute("DELETE FROM orders")
            self.assertEqual(list(db.execute(REPAIR)), [("A", 0), ("B", 0), ("D", 0)])
            db.executemany("INSERT INTO orders VALUES (?, 'B','open',30,100)",
                           [(101,), (102,), (103,)])
            self.assertEqual(list(db.execute(REPAIR)), [("A", 0), ("B", 3), ("D", 0)])
            db.execute("UPDATE accounts SET active=0")
            self.assertEqual(list(db.execute(REPAIR)), [])

    def test_specific_counterexamples(self):
        self.assertEqual(run(CASES["04"])[1], ((1, 5), (2, 1)))
        self.assertEqual(run(CASES["05"])[1], (("A",), ("B",), ("D",)))

    def test_reviewer_sees_same_change_without_answer(self):
        for case in CASES.values():
            plain = prompt(case, "plain")
            with_list = prompt(case, "checklist")
            self.assertEqual(with_list.replace(CHECKLIST + "\n\n", ""), plain)
            self.assertIn(patch(case), plain)
            self.assertNotIn(case.explanation, with_list)
            with closing(sqlite3.connect(":memory:")) as db:
                db.execute("PRAGMA foreign_keys=ON")
                db.executescript(inputs(case))
                self.assertEqual(tuple(db.execute(case.original)), case.expected)
                self.assertEqual(tuple(db.execute(case.proposed)), run(case)[1])


class ReviewTests(unittest.TestCase):
    def make_sheet(self, rows):
        stream = io.StringIO()
        csv.writer(stream).writerows([FIELDS, *rows])
        stream.seek(0)
        return stream

    def setUp(self):
        self.rows = [(k, m, run(CASES[k])[0], "Simulated, test only")
                     for k, m in review_order()]

    def test_sheet_requires_real_entries(self):
        stream = io.StringIO()
        sheet(stream)
        self.assertEqual(len(stream.getvalue().splitlines()), 13)
        stream.seek(0)
        with self.assertRaises(ValueError):
            score(stream)

    def test_known_verdicts(self):
        report = score(self.make_sheet(self.rows))
        for mode in MODES:
            self.assertEqual(report[mode]["missed_defects"], [])
            self.assertEqual(report[mode]["false_alarms"], [])
            self.assertEqual(report[mode]["defective_cases"], 3)
            self.assertEqual(report[mode]["correct_cases"], 3)

    def test_misses_and_false_alarms_are_distinct(self):
        self.rows[0] = ("01", "plain", "PASS", "Mock miss")
        self.rows[2] = ("02", "checklist", "FAIL", "Mock alarm")
        report = score(self.make_sheet(self.rows))
        self.assertEqual(report["plain"]["missed_defects"], ["01"])
        self.assertEqual(report["plain"]["false_alarms"], [])
        self.assertEqual(report["checklist"]["false_alarms"], ["02"])
        self.assertEqual(report["checklist"]["missed_defects"], [])

    def test_quoted_reason_must_be_complete(self):
        self.rows[-1] = ("06", "plain", "PASS", 'Two orders, one buyer.\n"Distinct" IDs.')
        data = self.make_sheet(self.rows).getvalue()
        self.assertEqual(score(io.StringIO(data))["plain"]["false_alarms"], [])
        truncated = data.rstrip().removesuffix('"')
        with self.assertRaises(csv.Error):
            score(io.StringIO(truncated))

    def test_reject_invalid_trials(self):
        for rows in [self.rows[:-1], self.rows + self.rows[:1],
                     self.rows[1:] + [("00", "plain", "PASS", "Invalid case")],
                     self.rows[1:] + [("01", "plain", "UNKNOWN", "Invalid verdict")],
                     self.rows[1:] + [("01", "plain", "PASS", "")]]:
            with self.assertRaises(ValueError):
                score(self.make_sheet(rows))


if __name__ == "__main__":
    unittest.main()
