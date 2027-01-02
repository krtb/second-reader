-- Run in an empty SQLite database. All data is synthetic.
-- Warehouse grain: one active user per day, with possible export repeats.
-- Dashboard grain: one user active on either day 30 or day 31.
-- Both sources use the same user IDs. The dashboard is an independent snapshot.
CREATE TEMP TABLE warehouse(user_id INTEGER NOT NULL, day_no INTEGER NOT NULL);
CREATE TEMP TABLE dashboard(user_id INTEGER PRIMARY KEY);

WITH RECURSIVE ids(id) AS (
    VALUES (1) UNION ALL SELECT id + 1 FROM ids WHERE id < 1255
)
INSERT INTO warehouse
SELECT id, CASE WHEN id > 1200 THEN 29 ELSE 30 + id % 2 END FROM ids;
INSERT INTO warehouse SELECT * FROM warehouse WHERE user_id <= 92;

WITH RECURSIVE ids(id) AS (
    VALUES (1) UNION ALL SELECT id + 1 FROM ids WHERE id < 1200
)
INSERT INTO dashboard SELECT id FROM ids;

-- Assign every extra row to exactly one step. A repeated out-of-window
-- user-day contributes one repeat and one excluded day, never three removals.
CREATE TEMP VIEW user_days AS
SELECT DISTINCT user_id, day_no FROM warehouse;

CREATE TEMP VIEW in_window AS
SELECT user_id FROM user_days WHERE day_no >= 30 AND day_no < 32;

CREATE TEMP VIEW active_users AS
SELECT DISTINCT user_id FROM in_window;

-- A net difference of zero can still conceal two different populations.
CREATE TEMP VIEW differences AS
SELECT user_id, 'warehouse only' AS side FROM active_users
WHERE user_id NOT IN (SELECT user_id FROM dashboard)
UNION ALL
SELECT user_id, 'dashboard only' FROM dashboard
WHERE user_id NOT IN (SELECT user_id FROM active_users);

CREATE TEMP VIEW reconciliation AS
SELECT (SELECT COUNT(*) FROM warehouse) AS raw_rows,
       (SELECT COUNT(*) FROM warehouse) - (SELECT COUNT(*) FROM user_days) AS repeats,
       (SELECT COUNT(*) FROM user_days) - (SELECT COUNT(*) FROM in_window) AS outside_window,
       (SELECT COUNT(*) FROM in_window) - (SELECT COUNT(*) FROM active_users) AS extra_active_days,
       (SELECT COUNT(*) FROM active_users) AS warehouse_users,
       (SELECT COUNT(*) FROM dashboard) AS dashboard_users,
       (SELECT COUNT(*) FROM differences WHERE side = 'warehouse only') AS warehouse_only,
       (SELECT COUNT(*) FROM differences WHERE side = 'dashboard only') AS dashboard_only;

SELECT * FROM reconciliation;
SELECT * FROM differences ORDER BY user_id;
