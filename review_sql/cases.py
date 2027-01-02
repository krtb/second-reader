"""Six synthetic customer requirements. Expected rows are written by hand."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    title: str
    requirement: str
    tables: tuple[str, ...]
    original: str
    proposed: str
    expected: tuple[tuple, ...]
    explanation: str
    impact: str
    follow_up: str


ORDERS = """SELECT a.id, COUNT(o.id) AS orders
FROM accounts AS a
LEFT JOIN orders AS o ON o.account_id = a.id
WHERE a.active = 1
GROUP BY a.id
ORDER BY a.id"""

PAID = """SELECT a.id, COUNT(CASE WHEN o.state = 'paid'
                        THEN o.id END) AS paid
FROM accounts AS a
LEFT JOIN orders AS o ON o.account_id = a.id
WHERE a.active = 1
GROUP BY a.id
ORDER BY a.id"""

DAYS = """SELECT id, day_no
FROM orders
WHERE day_no BETWEEN 30 AND 31
ORDER BY id"""

EVENTS = """SELECT event_day, COUNT(DISTINCT id) AS clicks
FROM events
GROUP BY event_day
ORDER BY event_day"""

HOLDOUT = """SELECT DISTINCT t.account_id
FROM samples AS t
WHERE t.split = 'test'
  AND NOT EXISTS (
    SELECT 1 FROM samples AS s
    WHERE s.split = 'train'
      AND s.account_id = t.account_id
  )
ORDER BY t.account_id"""

CUSTOMERS = """SELECT a.id
FROM accounts AS a
WHERE a.active = 1 AND EXISTS (
  SELECT 1 FROM orders AS o
  WHERE o.account_id = a.id
)
ORDER BY a.id"""


CASES = {
    "01": Case(
        "Orders per active account",
        "Show every active account once, including those with no orders. "
        "Count all of its orders, regardless of payment status.",
        ("accounts", "orders"), ORDERS, ORDERS.replace("COUNT(o.id)", "COUNT(*)"),
        (("A", 2), ("B", 0), ("D", 1)),
        "B has no orders. LEFT JOIN keeps a row for B with a NULL order ID. "
        "COUNT(*) counts that row. COUNT(o.id) skips the missing ID.",
        "The new report gives an account an order it never placed.",
        "Which customers would disappear if you changed to an inner join?",
    ),
    "02": Case(
        "Paid orders",
        "Show each active account once with its number of paid orders. "
        "Keep accounts with only open orders and accounts with no orders.",
        ("accounts", "orders"), PAID,
        """SELECT a.id, COUNT(o.id) AS paid
FROM accounts AS a
LEFT JOIN orders AS o ON o.account_id = a.id
                     AND o.state = 'paid'
WHERE a.active = 1
GROUP BY a.id
ORDER BY a.id""",
        (("A", 1), ("B", 0), ("D", 0)),
        "A has one paid order. The join condition removes open orders before matching. "
        "B and D stay visible with zero. The account filter removes inactive C.",
        "The new query preserves the paid counts, including both zero cases.",
        "What would happen to D if the payment filter moved into WHERE?",
    ),
    "03": Case(
        "The reporting window",
        "List each order and its integer day for days 30 and 31 inclusive. "
        "Include all accounts. Sort by order ID.",
        ("accounts", "orders"), DAYS,
        DAYS.replace("day_no BETWEEN 30 AND 31", "day_no >= 30 AND day_no < 32"),
        ((11, 30), (12, 31), (13, 31)),
        "The values are whole days. The lower bound includes 30 and the exclusive "
        "upper bound stops just before 32. Both include every order on day 31.",
        "The new filter covers the same two days.",
        "Which order would be added if the upper comparison used <= 32?",
    ),
    "04": Case(
        "Replayed exports",
        "Report daily click totals. An event ID identifies one click on a given day. "
        "Exports can repeat existing events and add late ones. Count each click once.",
        ("events",), EVENTS, EVENTS.replace("COUNT(DISTINCT id)", "COUNT(*)"),
        ((1, 3), (2, 1)),
        "Events 71 and 72 arrive in both batches. Event 73 arrives late. "
        "Day 1 has three clicks across five rows.",
        "The proposed total counts two old clicks again when the export is replayed.",
        "If the same event could be corrected or removed, what else would you need?",
    ),
    "05": Case(
        "Evaluation accounts",
        "Return each test account once, but only if that account never appeared "
        "in training, even during a different period. Sort by account ID.",
        ("samples",), HOLDOUT,
        HOLDOUT.replace("s.account_id = t.account_id",
                        "s.account_id = t.account_id AND s.period = t.period"),
        (("B",), ("D",)),
        "A appears in training and testing in different periods. Matching on "
        "period as well as account lets A back in. This test is about unseen accounts.",
        "The proposed evaluation includes a familiar account. We cannot infer "
        "the size or direction of any change in accuracy.",
        "When would testing a later period for the same account be the right goal?",
    ),
    "06": Case(
        "Active buyers",
        "List active accounts that placed at least one order. Show each ID once. "
        "Any payment status counts. Sort by account ID.",
        ("accounts", "orders"), CUSTOMERS,
        """SELECT DISTINCT a.id
FROM accounts AS a
JOIN orders AS o ON o.account_id = a.id
WHERE a.active = 1
ORDER BY a.id""",
        (("A",), ("D",)),
        "The report asks for buyers only. An inner join is appropriate here. "
        "DISTINCT collapses A's two orders. Inactive C and nonbuyer B are excluded.",
        "Both versions return the same list of active buyers.",
        "Would DISTINCT still give one row per account if you also selected order ID?",
    ),
}
