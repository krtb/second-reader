# 0005. Keep the three offline checks independent

Status: Accepted
Date: 2027-01-02

## Context

[0004](0004-toolkit.md) names the project **Report Integrity Toolkit**. The checks answer different questions. Matching user counts can hide different people, and a correct calculation can still leave a customer seeing an old value.

## Decision

Keep the SQLite design and [output paths from 0003](0003-report-replay.md#generated-files). Use **Report Replay** for the SQL walkthrough. Each check uses its own fictional data.

| Check | Source | Passing condition |
| --- | --- | --- |
| Cohort Diff | [Standalone SQL](../../review_sql/reconcile.sql) | After deduplication and date filtering, neither side has an unmatched user ID. |
| Report Replay | [Six paired queries](../../review_sql/cases.py) | The original must match the expected rows. The proposal passes only if it returns those same rows. Three deliberate failures exercise the check. |
| Score Delivery | [Independent verifier](../../score-delivery/verify.py) | Every field and first finding matches expectations for all nine accounts in the baseline and each of five controls. |

## Options considered

A single pass rate would mix user membership, query verdicts and diagnostic accuracy. A correct diagnosis can describe a broken report. Only paired query changes have reviewer verdicts.

## Consequences

Run Cohort Diff directly in SQLite or use the [offline explorer](../../review_sql/cohort.py). The [builder](../../review_sql/build.py) renders Cohort Diff and Report Replay, runs the score verifier in a separate process and writes all three pages alongside the order script and blank trials. The [build tests](../../review_sql/test_build.py) also simulate repairing storage and then the screen without changing the five controls or adding reviewer prompts.
