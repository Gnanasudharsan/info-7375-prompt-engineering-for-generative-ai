# Stranger run

## Status: no independent stranger yet. This is a self-test from a clean clone.
As of 2026-12-16 I had not found someone who did not help build DecisionTrace to run it. The assignment allows a documented self-test in that case. **This is not an independent stranger run**, and the limits below say why. If a stranger runs it before submission, their run will be added as its own section.

## Self-test, 2026-12-16 (by me, Gnanasudharsan)
- **Commit tested:** `986dafe`, cloned fresh from GitHub into an empty folder, `/tmp/selftest`.
- **Shell:** a new shell with no virtual environment active, recorded with `script` ([transcript](evidence/selftest/transcript-2026-12-16.txt)).
- **What I did:** ran every README command, in order, exactly as written.

| README step | Expected | Observed |
|---|---|---|
| clone, venv, `pip install -r requirements.txt` | installs pytest 8.4.2 | installed (from pip's cache) |
| `python -m pytest` | `166 passed` | `166 passed` |
| offline dev replay (`eval --model replay-dir:…`) | `passed: 12/12` | `passed: 12/12` |
| controlled-failure replay | `outcome: abstained` | `outcome: abstained` |
| gate: `apply` before `approve` | `refused: no_decision` | `refused: no_decision` |
| `approve`, then `apply` | `written: …` | `written: 94b2a3bd…` to `/tmp/stranger-register.jsonl` |

**Where I got stuck:** nowhere. Every command worked as written; no step was missing from the README.
**What I changed after the run:** nothing.

## Why this is weaker than a stranger run
- **Same machine:** same Mac, same user, same Python 3.15.2 already installed, and pip used cached packages. A clean machine might need Python installed first, or reveal a missing dependency.
- **Same person:** I know how the system works, so I could not get confused the way a newcomer might. A stranger tests whether the README *explains* enough; this only tests whether the commands *run*.
- **Demo approval:** the `approve` in this run took 9.5 seconds. It was a demonstration of the gate on a throwaway register in `/tmp`, not a real review.
- **Not covered:** a live `--model claude` run, which needs a Claude Code login.
