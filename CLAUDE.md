# Second Reader

A reviewer agent for proposed code changes on GitHub. It will read each change against a written checklist and return pass or fail with findings. Today the repo holds only a first API call.

## Read first

- `docs/decisions/` holds one file per architecture or process decision. Start with its README for the index.
- Add a new decision file whenever a choice would surprise a newcomer or took research to settle.

## Map

| Path | What it is |
| --- | --- |
| `first_call.py` | Sends one message to Claude and prints the reply, token counts and cost |
| `requirements.txt` | Python dependencies (`anthropic`, `python-dotenv`) |
| `.env.example` | Names the one variable needed, `ANTHROPIC_API_KEY` |
| `docs/decisions/` | Decision records |

## Run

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
