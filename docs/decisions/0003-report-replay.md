# 0003. Build Report Replay from independent SQLite checks

Status: Accepted for the SQLite design. [0004](0004-toolkit.md) supersedes the original naming.
Date: 2027-01-01

## Context

Second Reader started with a question about missed bugs and false alarms. [The first API call](0001-first-api-call.md) estimated the cost of a request. To judge a review, we also need an expected result that we can check independently of the reviewer.

## Decision

Use **Report Replay** as the project name and keep the repository at `second-reader`. Run two independent checks on fictional, in-memory SQLite databases. Generate offline pages and blind review inputs from the same sources used by the tests.

### SQL changes

[Cases](../../review_sql/cases.py) pair each customer requirement with hand-written expected rows, an original query and a change. [The runner](../../review_sql/review.py) loads [the sample tables](../../review_sql/fixture.sql), makes the database read-only and checks the original before grading the change. The [renderer](../../review_sql/render.py) embeds those rows in a local page. The browser switches between computed results.

The same runner creates a plain prompt and a checklist prompt for each case. The order alternates by case. Only the six paired changes count toward the comparison. Only the prompt files are blind. The scorer requires twelve complete, unique case and mode pairs. It compares recorded verdicts with SQLite results and reports misses and false alarms separately. It does not judge explanations.

### Score delivery

A [separate snapshot](../../score-delivery/fixture.sql) describes day 2. There is at most one score per account per day, one stored value per account and one screen observation per account. The [query](../../score-delivery/report.sql) starts with all expected accounts. It joins the scores for day 1 and day 2 separately so missing scores leave the account visible. The day 1 calculation gives context for a date that records the last change to the stored value. It reports the first issue in order of eligibility, mapping, calculation, storage and display.

[The verifier](../../score-delivery/verify.py) compares every returned field with expected rows. Each control starts over, changes one scenario and checks all accounts again. This checks the diagnosis even when the stored number is wrong. It adds no cases to the reviewer comparison.

### Generated files

[The builder](../../review_sql/build.py) writes both pages side by side in a new directory. It also generates the four-query SQL script and numbered prompts with an open sheet. The score verifier runs in a separate Python process.

| Prototype path | Repository or generated path |
| --- | --- |
| `How-it-works.png` | `docs/report-replay.png` |
| `Review-checklist.md` | `docs/review-checklist.md` |
| `Report-Replay.html` | `offline/Report-Replay.html` |
| `score-delivery/Score-delivery.html` | `offline/Score-delivery.html` |
| `account-replay.sql` | `offline/account-replay.sql` |
| `trials/` | `offline/trials/` |

To emit either page alone, redirect its output to an unused filename.

```sh
python3.12 -B review_sql/render.py > Report-Replay.html
python3.12 -I -B score-delivery/verify.py > Score-delivery.html
```

## Options considered

- Adding score delivery as a seventh case would change the comparison and mix a diagnostic with a yes-or-no SQL review.
- Keeping generated HTML and prompt copies in Git would let them diverge from the queries. Building from source keeps the expected rows, prompts and exported files testable together.

## Consequences

Building needs Python with SQLite. The build refuses to overwrite an existing run. Viewing the results needs only a browser. Sample agreement cannot establish correctness for every input. Simulated scorer tests give no evidence about a reviewer. Any broader comparison needs unseen cases and repeated runs.

## Sources

- [Original scope at 255ae67](https://github.com/krtb/second-reader/blob/255ae677298928800ec6ef6371a361640ff6da79/README.md)
- [SQL and scoring tests](../../review_sql/test_review.py)
- [Offline build checks](../../review_sql/test_build.py)
