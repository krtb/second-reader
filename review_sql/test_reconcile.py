"""Test the published SQL in fresh databases, including equal totals with different IDs."""
import sqlite3
import unittest
from pathlib import Path


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        script = Path(__file__).with_name("reconcile.sql").read_text(encoding="utf-8")
        self.db.executescript(script)

    def summary(self):
        return self.db.execute("SELECT * FROM reconciliation").fetchone()

    def test_reference_counts_and_membership(self):
        self.assertEqual(self.summary(), (1347, 92, 55, 0, 1200, 1200, 0, 0))
        self.assertEqual(self.db.execute("SELECT * FROM differences").fetchall(), [])

    def test_equal_totals_can_hide_a_swapped_user(self):
        self.db.execute("UPDATE dashboard SET user_id=9000 WHERE user_id=1")
        self.assertEqual(self.summary(), (1347, 92, 55, 0, 1200, 1200, 1, 1))
        self.assertCountEqual(self.db.execute("SELECT * FROM differences"),
                              [(1, "warehouse only"), (9000, "dashboard only")])

    def test_repeat_outside_window_is_subtracted_once(self):
        self.db.execute("INSERT INTO warehouse VALUES (1201, 29)")
        self.assertEqual(self.summary(), (1348, 93, 55, 0, 1200, 1200, 0, 0))

    def test_users_with_activity_inside_and_outside_count_once(self):
        self.db.execute("INSERT INTO warehouse VALUES (1201, 30)")
        self.db.execute("INSERT INTO warehouse VALUES (1, 32)")
        self.assertEqual(self.summary(), (1349, 92, 56, 0, 1201, 1200, 1, 0))

    def test_second_active_day_is_not_a_repeated_export(self):
        self.db.execute("INSERT INTO warehouse VALUES (1, 30)")
        self.assertEqual(self.summary(), (1348, 92, 55, 1, 1200, 1200, 0, 0))

    def test_missing_ids_are_rejected_in_both_sources(self):
        for statement in ("INSERT INTO warehouse VALUES (NULL, 30)",
                          "INSERT INTO dashboard VALUES (NULL)"):
            with self.subTest(statement=statement), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(statement)

    def test_window_cannot_duplicate_rows_or_reverse_dates(self):
        for statement in (
            "INSERT INTO report_window(first_day, end_exclusive) VALUES (30, 32)",
            "INSERT INTO report_window VALUES (2, 29, 32)",
            "UPDATE report_window SET end_exclusive = first_day",
            "UPDATE report_window SET end_exclusive = first_day - 1",
        ):
            with self.subTest(statement=statement), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(statement)
        self.assertEqual(self.summary(), (1347, 92, 55, 0, 1200, 1200, 0, 0))

    def test_boundaries_and_empty_inputs(self):
        self.db.executescript("DELETE FROM warehouse; DELETE FROM dashboard;")
        self.assertEqual(self.summary(), (0, 0, 0, 0, 0, 0, 0, 0))
        self.db.executemany("INSERT INTO warehouse VALUES (?, ?)",
                            [(1, 29), (2, 30), (3, 31), (4, 32)])
        self.assertEqual(self.summary(), (4, 0, 2, 0, 2, 0, 2, 0))
        self.assertCountEqual(self.db.execute("SELECT user_id FROM differences"), [(2,), (3,)])
