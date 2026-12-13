# 0001. Start with a single Python script on the Anthropic SDK

Status: Accepted
Date: 2026-11-30 (recorded 2026-12-12 from the code merged in PR 1)

## Context

The project needed a working call to Claude before any reviewer logic. Cost per run matters because a reviewer runs on every proposed change.

## Decision

`first_call.py` is one flat script. It uses the official `anthropic` Python SDK, loads the key from `.env` with `python-dotenv`, and prints the reply, stop reason, token counts and cost.

## Details worth knowing

- The model id lives in one constant, `MODEL`, currently `claude-sonnet-5-5`.
- Prices are constants in US dollars per million tokens, with the date they were checked from the Claude API pricing page (2026-11-30).
- The reply is joined from text blocks only, because a response can hold non-text blocks.
- `max_tokens` is 1024.

## Consequences

- Easy to read and run. No package structure yet.
- Prices go stale. Recheck the pricing page before trusting the cost line.
- The reviewer logic will need a real module layout. Record that change as a new decision.

## Sources

- `first_call.py`
- PR 1, merged 2026-12-04 as commit `a0e1d27`
