# Second Reader

If I give an AI reviewer a checklist, will it catch more bugs? How often will it flag code that’s fine?

Before I start comparing reviews, I want to know what one call to Claude costs.

[The first script](first_call.py) asks Claude for a one-sentence greeting. It prints the reply, why Claude stopped, the input and output token counts and an estimated cost. **It doesn’t review code yet.**

## Try the first call

These steps use Git and Python 3.12 on macOS or Linux. The live call also needs a Claude API key with access to the model named in [first_call.py](first_call.py).

```bash
git clone https://github.com/krtb/second-reader.git
cd second-reader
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

## What I’ll test next

I’ll give the reviewer the same code changes twice, once with a checklist and once without. I’ll include changes with known bugs and changes that are correct. Then I’ll count the bugs it missed and the false alarms in each group.

[Why I started with one API call](docs/decisions/0001-first-api-call.md)
