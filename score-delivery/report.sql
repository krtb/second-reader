-- The requested day belongs in the join. An absent score must leave an account to inspect.
-- Report the first discrepancy. A matching value alone cannot prove that a write ran.
SELECT a.account, prior.score AS previous_score, s.score AS current_score,
       d.score AS stored_score, d.last_change, v.score AS visible_score, v.display_seen,
       CASE WHEN a.eligible = 0 AND (d.score IS NOT NULL OR v.score IS NOT NULL) THEN 'Retained value'
            WHEN a.eligible = 0 THEN 'Out of scope'
            WHEN a.mapped = 0 THEN 'Identity unconfirmed'
            WHEN s.score IS NULL THEN 'No current score'
            WHEN d.score IS NULL THEN 'No stored score'
            WHEN d.score <> s.score THEN 'Stored value differs'
            WHEN v.display_seen IS NOT 1 THEN 'Screen unchecked'
            WHEN v.score IS NULL THEN 'Screen blank'
            WHEN v.score <> s.score THEN 'Screen differs'
            ELSE 'Values agree' END AS finding
FROM expected AS a
LEFT JOIN scores AS prior ON prior.account = a.account AND prior.day = :day - 1
LEFT JOIN scores AS s ON s.account = a.account AND s.day = :day
LEFT JOIN destination AS d ON d.account = a.account
LEFT JOIN screen AS v ON v.account = a.account
ORDER BY a.account
