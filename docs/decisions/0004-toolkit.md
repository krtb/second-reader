# 0004. Name the project Report Integrity Toolkit

Status: Accepted
Date: 2027-01-02

## Context

The project now includes user reconciliation, SQL review and score delivery diagnostics. Report Replay described the SQL example. Cohort Diff describes the user comparison.

## Decision

Use **Report Integrity Toolkit** for the project and `krtb/report-integrity-toolkit` for the repository. This supersedes the naming portion of [0003](0003-report-replay.md). Call the user comparison **Cohort Diff**.

## Options considered

Report Integrity alone leaves the type of project unclear. Cohort Diff omits score delivery and SQL review.

## Consequences

Keep the generated `Report-Replay.html` and `account-replay.sql` filenames for existing workflows. Saved runs keep their original contents. Generate a fresh directory to see the current pages.

## Sources

- [User comparison](../../review_sql/reconcile.sql)
- [SQL cases](../../review_sql/cases.py)
- [Score delivery](../../score-delivery/report.sql)
