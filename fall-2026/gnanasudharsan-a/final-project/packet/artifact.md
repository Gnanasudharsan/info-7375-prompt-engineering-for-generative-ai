# Artifact

> Drafted by Claude (claude.ai chat) on 2026-12-16; to be checked by me against a fresh clone.

**DecisionTrace** is a Python package (`decisiontrace/`, standard library only) plus a CLI, `python -m decisiontrace`.

| Part | Where |
|---|---|
| Loop: observe → decide → act → record → stop; budget of 8 steps and 1 retry; STOP file | [decisiontrace/loop.py](../decisiontrace/loop.py) |
| Read-only tools | [decisiontrace/tools.py](../decisiontrace/tools.py) |
| Permission policy, enforced in code | [decisiontrace/policy.py](../decisiontrace/policy.py) |
| Verifier (the stop condition that isn't the model's word) | [decisiontrace/verify.py](../decisiontrace/verify.py), [decisiontrace/status.py](../decisiontrace/status.py) |
| Human gate and register | [decisiontrace/gate.py](../decisiontrace/gate.py), [decisiontrace/register.py](../decisiontrace/register.py) |
| Live model (`claude -p`, the only process it starts) | [decisiontrace/model_claude.py](../decisiontrace/model_claude.py) |
| Replay and recording | [decisiontrace/models.py](../decisiontrace/models.py) |
| CLI: `ask`, `approve`, `apply`, `eval` | [decisiontrace/cli.py](../decisiontrace/cli.py) |
| System prompt v1 (written by me) | [prompts/system.md](../prompts/system.md) |

## How to run it
The exact commands are in the [README](../README.md): fresh clone, tests, an offline replay of the recorded evals (no Claude login needed), and live runs (need a Claude Code login).

## State
- **State it keeps:** `runs/<id>/ledger.jsonl` (every step), `proposal.json`, `approvals.jsonl`, `reviews.jsonl`, `register.jsonl` (the code only appends; the file is not protected from other local processes).
- **What it can write:** its own run files, and the register, only after an allowing gate.
- **What it can send:** question plus document excerpts to Anthropic through `claude -p`.
- **What it never does:** send, post, delete, or touch the network otherwise.
