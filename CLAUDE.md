# Report Integrity Toolkit

Offline reporting diagnostics. Reconcile user IDs, check SQL changes against expected rows and trace scores from calculation to display. Use only fictional inputs. The optional checklist experiment covers only the six query changes.

## Read first

- `docs/decisions/` holds one file per architecture or process decision. Start with its README for the index.
- Add a new decision file whenever a choice would surprise a newcomer or took research to settle.

## Map

| Path | What it is |
| --- | --- |
| `review_sql/` | Synthetic SQLite cases, offline pages, review scorer and tests |
| `review_sql/reconcile.sql` | Standalone user membership comparison with synthetic inputs |
| `review_sql/cohort.py` | Builds the interactive Cohort Diff page from the standalone SQL |
| `score-delivery/` | Independent day 2 checks of computed, stored and visible scores |
| `offline/` | Generated pages, standalone SQL and blank review materials |
| `first_call.py` | Sends one message to Claude and prints the reply, token counts and cost |
| `requirements.txt` | Python dependencies (`anthropic`, `python-dotenv`) |
| `.env.example` | Names the one variable needed, `ANTHROPIC_API_KEY` |
| `docs/decisions/` | Decision records |

## Run offline

```sh
sqlite3 -header -column :memory: < review_sql/reconcile.sql
python3.12 -B review_sql/build.py offline  # use a new directory for each run
python3.12 -B review_sql/review.py verify
python3.12 -B -m unittest discover -s review_sql -v
```

## Optional live call with a separate cost

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then add your own key
python first_call.py
```

## Rules for agents

- Never read, print or commit `.env`. It is gitignored.
- Commits use the GitHub noreply address set in this repo's local Git config. Do not change global Git settings. See decision 0002.
- main is guarded by the "Protect main" ruleset. Every change lands through a pull request, and force pushes are blocked.
- Merge on GitHub only after the owner confirms "Keep my email addresses private" is on. Then check the merge commit author. See decision 0002.
- Branch from freshly fetched `origin/main`. Never commit to `main`. Open pull requests as drafts.
- Prices in code carry the date they were checked. Recheck before quoting a cost.
