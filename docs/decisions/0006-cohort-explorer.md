# 0006. Precompute Cohort Diff scenarios in SQLite

Status: Accepted
Date: 2027-01-02

## Context

[The standalone query](../../review_sql/reconcile.sql) explains how 1,347 export rows reconcile to 1,200 users. A reader can change one ID and still see matching totals. We want the browser to show the exact rows behind that result offline.

## Decision

[The renderer](../../review_sql/cohort.py) starts a fresh in-memory database for each combination of warehouse window, repeated exports, dashboard IDs and second-day activity. The dashboard window stays fixed. Each variation changes the fixture before the final queries run. Identical lists of rows are stored once in the page.

[The page](../../review_sql/cohort.html) selects the corresponding SQLite result, filters the displayed rows and assembles a downloadable script from the same setup, changes and final queries. Changing a filter in the inspector never changes the report totals.

## Options considered

Rewriting the comparison in JavaScript would create two implementations of the membership rules. Shipping a browser database would add a dependency for a fixed set of fictional inputs.

## Consequences

The generated page works as a single local file. Adding settings multiplies the number of snapshots to build and test. The browser supports only the supplied scenarios. Run the exported SQL in a new SQLite database to explore other inputs.

## Sources

- [Standalone SQL tests](../../review_sql/test_reconcile.py)
- [Generated page checks](../../review_sql/test_build.py)

## Optional browser check

On a machine with Node.js, Playwright and Chromium installed, run
`node review_sql/test_cohort.cjs offline/Cohort-Diff.html` after building.
Substitute your output directory if needed. This checks keyboard controls,
search persistence and table roles at three widths. The Python build and
unit tests still require only the standard library.
