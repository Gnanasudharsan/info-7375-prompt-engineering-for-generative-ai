# Job-Search Agent 4 — The Plan, the Evidence, and the Memory
INFO 7375, Gnanasudharsan Ashokumar. Persona: Ananya Rao (fictional). **Started from my JS3 agent** (js3-filter-tool-score, de8619df).
**Read in this order:** PLAN.md (+ review/) → EVIDENCE_MATRIX.md → MEMORY.md → PREMORTEM.md → WORKERS.md → FRICTIONAL.md → SOURCES.md.

## Toolchain
Python 3.15.2, pytest 8.4.2, macOS 27.2.1, git 2.54.0, Claude Code 2.1.33x (`claude -p` for the review and worker B). Language: Python.

## Commands
```bash
git clone https://github.com/Gnanasudharsan/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/gnanasudharsan-a/js4-plan-evidence-memory
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
python -m pytest -q                                         # 214 tests, offline
python scripts/recount.py runs/20261130T172844Z-live/raw    # independent recount of the day-2 bodies
python scripts/trigger_premortem.py                         # premortem P1 on a COPY of state/memory.json
```
The runs (already done; outputs committed; re-running them writes a new memory version):
`python scripts/run_js4.py --replay saved/20261119T162945Z --skip-worker-b` (day 1, no network) and
`python scripts/run_js4.py --live --plant-error --plant-injection` (day 2: GET to 3 allow-listed hosts, up to 10 `claude -p` calls).

## What ran (2026-11-30)
- Day 1 (**seeded**: replayed from my saved real 2026-11-19 responses): runs/20261130T172341Z-replay, memory v0→v1, 899 facts.
- First live run crashed in S5 (runner bug), memory unchanged: runs/20261130T172529Z-live (kept as evidence).
- Day 2 (**live**): runs/20261130T172844Z-live, memory v1→v2 (71 added, 65 removed, 834 still present); the **PLANTED** count and the **PLANTED** injection posting are labeled in the run.

## Sign-off — Job-Search Agent 4
**Checked**
- Memory versions, CE1 (failed board → not_observed), the stale-write and lock refusals, the notes schema and injection handling: tests/test_js4_memory_notes_checks.py, committed (a3970ddd) before any JS4 code existed.
- The S5 live path: tests/test_js4_runner_live_s5.py (Claude Code's regression test, which failed before the fix and passed after).
- The day-2 counts: by recomputation, by hand (evidence/hand_recount_2026-11-30.txt: 629/175/101), and by scripts/recount.py; the planted 630 was caught.
- Fresh is not true: 5 postings remembered as live answered HTTP 404 (evidence/fresh_is_not_true_2026-11-30.txt).
- Premortem P1 (LockHeld, StaleWrite) and P2 (injection stored as data, obeyed by neither worker), triggered after PREMORTEM.md was committed (9bab4755).

**How:** tests I committed before reading Claude Code's code (drafted with Claude chat); by recomputation (hand recount); by running the triggers and reading the files they wrote; with Claude's help for the plan review, the build (Claude Code) and the drafts of these documents (SOURCES.md says which).

**Not checked**
- Liveness and removal for Ashby/Lever postings; 60 of the 65 removals rest on absence from the board list alone.
- Whether a posting answering 200 is actually still accepting applications; whether any quoted sentence means what a reader would take it to mean.
- Worker B on 2 of its top 10 (its time cap ran out); more than one trial of the concurrent-writer race.
- Any human review of PLAN.md; my only reviewer was Claude.

**Not claiming:** that the postings' details are true beyond what the source says; that any employer would sponsor this fictional candidate; that worker A and worker B are independent opinions; that memory describes the world after each fact's `observed_at`.

**Signed:** Gnanasudharsan Ashokumar, 2026-11-30. I read and corrected every line above.

## Driver's seat
| Claude should | I should | why it stays mine |
|---|---|---|
| draft the plan, review it, build the code to my tests, run the checks and report every FAIL | decide which review criticisms are true, set the budgets, decide what counts as a fact | the plan and the budgets are my promises about what the agent may do |
| propose checks and say what each one catches | **decide which check counts as independent** | Claude wrote both the generator and recount.py in one session; only I can judge whether a check shares the generator's blind spots (the quote check does; the per-posting API does not) |
| run two workers and show their disagreements | read the disagreements and decide | two readings of the same text are not two pieces of evidence |
| | sign off | the cost of trusting a wrong "still live" falls on the person applying |
