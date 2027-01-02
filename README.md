# Report Integrity Toolkit

**Reconcile counts, verify SQL changes and trace score discrepancies.** Each example uses fictional data and runs locally. Start with the question closest to yours.

| Question | What to check |
| --- | --- |
| [Why does the warehouse have 147 extra rows?](#cohort-diff) | Compare user IDs after accounting for repeated exports and the reporting window. |
| [Why does a score look old?](#why-does-a-score-look-old) | Follow the score from calculation to storage to the screen across nine accounts. |
| [How did a report invent an order?](#trace-an-extra-order) | Inspect the rows behind a count and replay six proposed SQL changes. |

## How to investigate a discrepancy

In **Score Delivery**, a fictional account shows an old score. These five questions separate what the report shows from what still needs investigation.

| Question | Score delivery example, account D |
| --- | --- |
| What did we expect? | The stored score should match today’s calculation of 86. |
| What did we observe? | Both storage and the screen show 42. |
| Where do the values first differ? | Between calculation and storage. |
| What remains unknown? | Did the write fail, arrive late or target a different record? |
| What should we inspect next? | Match the source version and destination ID to a timestamped write receipt. |

## Cohort Diff

A dashboard shows **1,200 active users**. A warehouse export contains **1,347 rows**. The dashboard counts each user once across days 30 and 31. The export records activity by user and day, and batches can overlap. Both sources use the same user IDs.

### Try it in a browser

Follow the [build steps](#reproduce-the-report) and open **`offline/Cohort-Diff.html`**. Start with **Swap one ID**. The totals stay at 1,200, but user 1 appears only in the warehouse and 9000 only on the dashboard. **Restore IDs** brings the lists back into agreement.

| Change one setting after Reset | What to look for |
| --- | --- |
| Select **Two replays** | The raw count rises to 1,439. Removing 184 repeated rows leaves the same users. |
| Include **Days 29–31** | The warehouse gains 55 users. The dashboard still covers days 30 and 31. |
| Check **User 1 active on days 30 and 31** | User 1 has rows for days 30, 31 and 31. One row repeats. The other two represent distinct days for the same person. |

Combine settings, search for an exact user ID or choose **Inspect and download the SQL**. Each of the 72 combinations uses a result calculated by SQLite during the build. The downloaded script recreates the selected example in an empty database. The comparison passes only when both lists of unmatched IDs are empty.

### Reproduce the baseline in SQLite

Run the [standalone example](review_sql/reconcile.sql) with the SQLite command-line shell from the repository root.

```sh
sqlite3 -header -column :memory: < review_sql/reconcile.sql
```

| Step | Rows removed | Remaining |
| --- | ---: | ---: |
| Start with the warehouse export | 0 | 1,347 |
| Keep one row per user and day | 92 | 1,255 |
| Keep only days 30 and 31 | 55 | 1,200 |
| Count each user once across both days | 0 | 1,200 |

**Matching totals can hide different users.** The final query lists IDs found on only one side. The sample returns none. Try replacing one dashboard user while keeping the count fixed.

```sh
sqlite3 -header -column :memory: <<'SQL'
.read review_sql/reconcile.sql
UPDATE dashboard SET user_id = 9000 WHERE user_id = 1;
SELECT * FROM differences ORDER BY user_id;
SQL
```

Both totals are still 1,200. User 1 appears only in the warehouse and user 9000 only on the dashboard. Check the identity mapping before accepting the report. The [tests](review_sql/test_reconcile.py) also cover repeated rows outside the window and users active on both days.

## Trace an extra order

In **Report Replay**, a customer who never placed an order sees **1** on their report. The only edit was changing `COUNT(o.id)` to `COUNT(*)`. Both queries run.

The report needs one row for every active account. A left join keeps account B even when there are no orders to attach. The proposed edit counts that row as an order.

![Account B has no orders. The join leaves a row with a missing order ID. Counting that row gives the customer one invented order.](docs/report-replay.png)

**Keep the original query.** It counts order IDs and skips the missing ID. For an equivalent query, [count orders first](review_sql/account_orders.sql), join those totals to active accounts, then use `COALESCE` to show zero where a total is missing.

## Reproduce the report

From the repository root, use Python 3.12 with SQLite. The replays use only synthetic data and the standard library. They need no server or API key. The commands assume that `offline/` does not exist. If it does, use a new directory name throughout to protect saved results.

```sh
python3.12 -B review_sql/build.py offline
python3.12 -B review_sql/review.py verify
python3.12 -B -m unittest discover -s review_sql -v
```

Open **`offline/Report-Replay.html`** in a browser. Select **Proposed change** and expand **Inspect the joined rows**. B has a missing order ID. Switch to **Original** to see the count go from one to zero. Run the same four queries in order with the SQLite shell.

```sh
sqlite3 -header -column :memory: < offline/account-replay.sql
```

| Version | What B sees | Why |
| --- | --- | --- |
| Original | 0 | `COUNT(o.id)` counts only orders with an ID |
| Proposed change | 1 | `COUNT(*)` counts the row kept for B |
| Try an inner join | No account | The join removes B because there is no match |
| Count orders first | 0 | Only real orders enter the count |

**The order report passes when it returns exactly A = 2, B = 0 and D = 1.** Inactive C stays out. A fix that drops B fails even if the other totals are right.

## Read the checks

For each of [six cases](review_sql/cases.py), SQLite runs the original and proposed queries against the same sample. The original must match the expected rows written in advance. A mismatch there stops the check. For the proposal, `PASS` means every row matches on this sample. `FAIL` shows a counterexample.

| Expected verdict | Cases | What to look for |
| --- | --- | --- |
| FAIL | 01, 04, 05 | B gets an extra order, three clicks become five, or a training account slips into the test set |
| PASS | 02, 03, 06 | Paid counts, the two-day window and the active buyer list stay correct |

The tests should finish with **`OK`**. They check both groups, including the three deliberate failures. A passing sample leaves other inputs untested. The [report review sheet](docs/review-checklist.md) covers questions outside these checks.

## Why does a score look old?

Follow [the build steps](#reproduce-the-report) and open **`offline/Score-delivery.html`**. A and D both show day 1 as their last change. That date records when the stored number last changed. Compare the two calculations with what the customer sees.

| Account | Day 1 | Day 2 | Stored | On screen | What to check |
| --- | --- | --- | --- | --- | --- |
| A | 72 | 72 | 72 | 72 | Values agree. The old date is consistent with an unchanged score. |
| D | 42 | 86 | 42 | 42 | Check whether the destination received 86. Updating the date alone leaves the customer looking at 42. |

The [diagnostic](score-delivery/report.sql) checks eligibility and account identity, then compares the calculation, stored value and observed screen. **Zero** is a valid score. **Blank** means the value is missing. **Unseen** means nobody checked the screen. These fictional records are complete by design. The first discrepancy tells us where to look, without proving delivery, root cause or customer impact.

**What would fix D’s report?** Changing the date alone leaves `Stored value differs`. Storing 86 reveals the next problem, `Screen differs`, because the customer still sees 42. When the screen also shows 86, the finding becomes `Values agree`. The [regression test](review_sql/test_build.py) checks both repairs and verifies that the other eight accounts stay the same.

Before writing the page, the build checks all nine rows, including both days’ scores. It repeats the check with five separate changes to the sample. A pass means the diagnostic found the expected differences. Each example uses separate data. Account B in one example has no connection to B in the other.

## Build layout

The build generates all three HTML pages, the standalone order SQL and the review materials under `offline/`. Git ignores that directory. The original diagram lives in [docs](docs/report-replay.png).

See [the architecture](docs/decisions/0005-offline-checks.md) for the three independent checks and [the naming decision](docs/decisions/0004-toolkit.md) for legacy filenames. The [earlier cost experiment](first_call.py) uses [separate dependencies](requirements.txt) and makes a paid API call when run. The offline build never imports it.

AI coding assistants generated the initial implementation and synthetic examples. The checks establish behavior on these fixtures. They do not measure production impact.

<details>
<summary>Optional checklist experiment (parked)</summary>

## Blind review inputs

**No AI reviewer has been measured.** The original question is whether a checklist reduces missed defects without adding false alarms. Only the six SQL cases enter this comparison.

The build writes `offline/trials/01.txt` through `12.txt` and a blank `decisions.csv` in the same folder. Each case appears twice. Only the checklist changes. The HTML contains the answers, so share only one numbered prompt per fresh session, in order. Keep the reviewer, settings and tools fixed. Save the settings and raw responses separately.

Save a copy of the CSV as `offline/completed.csv`. Preserve the two-digit case IDs and treat reasons as plain text. Leave missing answers `OPEN`. The scorer requires a verdict and reason for all twelve rows.

```sh
python3.12 -B review_sql/review.py score offline/completed.csv
```

A miss approves a faulty change. A false alarm rejects a correct change. The scorer reports them separately for each mode. Check the reasons by hand. In **Test a checklist**, select **Save trial** for each response and download the CSV before closing. Reloading clears the page.

</details>

<details>
<summary>Optional setup for the original API cost experiment</summary>

These steps use Git and Python 3.12 on macOS or Linux. The live call also needs a Claude API key with access to the model named in [first_call.py](first_call.py).

```bash
git clone https://github.com/krtb/report-integrity-toolkit.git
cd report-integrity-toolkit
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

If `ANTHROPIC_API_KEY` is already set in your shell, you’re ready to run the script. Otherwise, copy [.env.example](.env.example) to `.env` if that file doesn’t exist. Open `.env` in a local editor and set `ANTHROPIC_API_KEY`. Keep the key out of Git.

**The next command makes a real API call and may incur a charge.** You can [read the script](first_call.py) without running it.

```sh
python first_call.py
```

Look for `Reply`, `Stop reason`, `Input tokens`, `Output tokens` and `Cost`. The estimate uses prices saved in the script. Check [current API pricing](https://platform.claude.com/docs/en/about-claude/pricing) before relying on it.

</details>
