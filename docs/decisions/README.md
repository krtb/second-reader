# Decision records

One file per decision, numbered in order. A record is never edited to change its outcome. To reverse one, add a new record that names the old one as superseded.

## Index

| No. | Decision | Status | Date |
| --- | --- | --- | --- |
| [0001](0001-first-api-call.md) | Start with a single Python script on the Anthropic SDK | Accepted | 2026-11-30 |
| [0002](0002-commit-identity-and-merge-path.md) | Noreply commit identity, private email setting, no history rewrite for PR 1 | Accepted | 2026-12-12 |
| [0003](0003-report-replay.md) | Build Report Replay from independent SQLite checks | Proposed | 2027-01-01 |
| [0004](0004-toolkit.md) | Name the project Report Integrity Toolkit | Accepted | 2027-01-02 |

## Template

Copy this into `NNNN-short-name.md`.

```markdown
# NNNN. Title

Status: Proposed | Accepted | Superseded by NNNN
Date: YYYY-MM-DD

## Context
What forced a choice. Facts only, each with its source.

## Decision
What we chose, in one or two sentences.

## Options considered
One short section per option, headed by its name.

## Consequences
What gets easier, what gets harder, what to watch.

## Sources
Links or commands that back the facts above.
```
