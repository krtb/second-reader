WITH totals AS (
  SELECT account_id, COUNT(*) AS n
  FROM orders GROUP BY account_id
)
SELECT a.id, COALESCE(t.n, 0) AS orders
FROM accounts AS a
LEFT JOIN totals AS t ON t.account_id = a.id
WHERE a.active = 1
ORDER BY a.id;
