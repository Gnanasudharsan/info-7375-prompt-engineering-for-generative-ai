# Stranger run

## Stranger run, 2026-12-20: Rithika Sankar Rajeswari
- **Who:** Rithika Sankar Rajeswari, a friend who did not help build DecisionTrace. She agreed to be named.
- **Her machine:** her own Mac (`Darwin 27.2.0`) with **Python 3.15.3**. I built and tested on Python 3.15.2.
- **What she received:** a zip of commit `f79f23b` (exported from GitHub with `git archive`), with `run-stranger.sh` added, and a short message with four Terminal commands: check Python, `cd` into the folder, run the script under `script`, and open the output.
- **What `run-stranger.sh` does:** runs the README's commands in order (create the venv and install, tests, offline dev replay, controlled-failure replay, then the gate: apply → approve → apply), printing the expected result before each step. It also deletes leftovers from earlier runs, so it can be run twice.
- **What she did:** ran it on 2026-12-20 at 12:17 ET and typed `approve` at step 7. She sent back the recording ([stranger-output-2026-12-20.txt](evidence/stranger/stranger-output-2026-12-20.txt)); I checked it contains no personal paths or addresses.

| Step | Expected | Observed on her Mac |
|---|---|---|
| tests | `166 passed` | `166 passed in 0.37s` |
| offline dev replay | `passed: 12/12` | `passed: 12/12` |
| controlled-failure replay | `outcome: abstained` | `outcome: abstained` |
| gate: apply before approve | `refused: no_decision` | `refused: no_decision` |
| approve, then apply | `written: …` | `written: 94b2a3bd…` |

- **Where she got stuck:** nowhere. She reported that nothing failed.
- **Did I help:** no. I only asked her to run the file. I did not watch her run it live.
- **What I changed afterwards:** nothing.
- **What it showed beyond my self-test:** the project runs on a second Mac with a different Python version, from a zip rather than my working folder. Her approval was recorded as **`gnanasudharsan`**, not her name, which is audit finding R2 seen live: the gate labels the decision with the configured approver and does not authenticate who typed it.
- **What it does not show:** she ran a script I wrote, not the README itself, so this tests that the commands **run** on another machine, not that the README **explains** enough on its own. Her approval took 9.6 seconds; it was a gate demonstration on a throwaway register in `/tmp`, not a review. No Linux or Windows machine, and no live `--model claude` run.

## Earlier: self-test from a clean clone (no stranger yet at that point)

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
