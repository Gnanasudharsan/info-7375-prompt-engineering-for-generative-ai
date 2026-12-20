# DecisionTrace — a supervised decision-memory agent

INFO 7375 Final Project · Gnanasudharsan Ashokumar · Fall 2026 · Language: **Python**

DecisionTrace answers *"why did we decide X, and where does it stand now?"* over a fictional company's meeting notes, tickets and emails (Northwind Logistics; every document is synthetic). An agent loop investigates with read-only tools. A plain-Python verifier checks every quote, date and work status against the sources. Nothing reaches the decision register until a person approves exactly what they were shown.

**Not for:** real company data, judging people, or making decisions. It records decisions people already made, after a person checks the record. See [brief.md](packet/brief.md).

## Changed since October

My October pitch was a question-answering tool with retrieve → answer → verify → retry. DecisionTrace is now an agent with a tool permission policy, a step budget, persistent state, a STOP switch, and a human gate guarding the one write the system can make. I did not submit Update 1; the project grows directly from the October pitch. Details: [brief.md, "What changed since October"](packet/brief.md#what-changed-since-october).

## Demo

- Video (5 min or less, my own narration): https://youtu.be/R1--aPV2IUY (Unlisted)
- Filename: `DecisionTrace-demo.mp4` (not in git; MP4s are kept out of GitHub)
- SHA-256: `551f29810f6317a2531c5dedac55c32ad2852b6052050b07202927e5c24446b0`
- Recorded 2026-12-20. Every run shown is a replay of recorded model replies, run offline; the controlled-failure scene uses a deliberately tampered replay. Demo approvals were written to /tmp files, not the real register.
- Editing (zoom, held frames, title cards, audio leveling) was done with help from Claude chat; see SOURCES.md.

## Where the agentic parts live
| Requirement | Where |
|---|---|
| Loop with exits and a budget (8 steps, 1 retry, STOP file) | [loop.py](decisiontrace/loop.py) |
| Tools + permission policy enforced in code | [tools.py](decisiontrace/tools.py), [policy.py](decisiontrace/policy.py), [action-surface-map.md](packet/action-surface-map.md) |
| Memory and state | `runs/<id>/ledger.jsonl`, `approvals.jsonl`, `reviews.jsonl`, `register.jsonl` |
| Stop condition that isn't "the model said it was done" | [verify.py](decisiontrace/verify.py), [status.py](decisiontrace/status.py) |
| Human gate bound to what the approver saw | [gate.py](decisiontrace/gate.py), [register.py](decisiontrace/register.py), [gates.md](packet/gates.md) |

## Toolchain
Python 3.15.2 (3.12+ should work; only 3.15.2 was tested) · pytest 8.4.2 · macOS 27.2.1 · Claude Code 2.1.340, needed for live runs only.

## Run it from a fresh clone (no Claude login needed)
```bash
git clone https://github.com/Gnanasudharsan/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/gnanasudharsan-a/final-project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```
Expected: `166 passed`.

**Replay the recorded dev evaluation offline.** This re-runs the verifier on every recorded live reply:
```bash
mkdir -p /tmp/replays/dev
for f in evals/dev-01-prompt-v1/runs/*/model_replies.jsonl; do cp "$f" /tmp/replays/dev/$(basename $(dirname "$f")).jsonl; done
python -m decisiontrace eval questions/dev.jsonl --model replay-dir:/tmp/replays/dev --out /tmp/dev-replay
```
Expected: `passed: 12/12`. If `/tmp/dev-replay` already exists, delete it or pick another `--out`; eval never overwrites.

**Replay the controlled failure.** This is a recorded answer altered on purpose to claim the migration is done:
```bash
python -m decisiontrace ask "What is the current status of the migration from PostgreSQL to DynamoDB?" --model replay:evidence/controlled_failure/tampered_d01.jsonl --run-id stranger-cf
```
Expected: `outcome: abstained`. The ledger shows `status_mismatch`, and no proposal is written.

**Try the human gate.** `approve` needs a real terminal and waits for you to type:
```bash
python -m decisiontrace ask "What is the current status of the migration from PostgreSQL to DynamoDB?" --model replay:evals/dev-01-prompt-v1/runs/d01/model_replies.jsonl --run-id stranger-gate
python -m decisiontrace apply runs/stranger-gate/proposal.json --register /tmp/stranger-register.jsonl --approvals /tmp/stranger-approvals.jsonl
python -m decisiontrace approve runs/stranger-gate/proposal.json --approvals /tmp/stranger-approvals.jsonl --reviews /tmp/stranger-reviews.jsonl
python -m decisiontrace apply runs/stranger-gate/proposal.json --register /tmp/stranger-register.jsonl --approvals /tmp/stranger-approvals.jsonl
```
Expected: the first `apply` gives `refused: no_decision`. After you type `approve`, the second `apply` gives `written: …`.

## Live runs (need a Claude Code login)
```bash
python -m decisiontrace ask "Where does the label-printer switch stand?" --model claude --run-id my-live-1
```
Each step starts one fresh `claude -p` process with every tool disabled. Every reply is recorded to `runs/<id>/model_replies.jsonl`.

## What ran, and what did not
- **Ran:**
  - 166 tests (157 before the audit, plus the Contract 5 fixes).
  - Live baseline `live-001`: `budget_exhausted`, which led to the Contract 4 fixes.
  - Live dev eval: **12/12**.
  - Live held-out eval, run **once** at tag `freeze-v1`: **12/12**, with 3 answers on the last allowed step. Caveat: I showed the held-out questions to the Claude chat helping me (evidence.md §8).
  - A read-only `claude -p` review: 20 findings. R1, a real gap in the gate, was reproduced and fixed, tests first ([audit-note.md](packet/audit-note.md)).
  - Controlled failure, triggered on purpose and caught.
  - One real approval to the register.
  - Duplicate and stale-source refusals.
  - Details in [evidence.md](packet/evidence.md).
- **Did not run or measure:**
  - Model run-to-run variation (one live run per question).
  - Any real (non-synthetic) data.
  - Whether each quote supports its claim. Code doesn't check this; the human at the gate does (F6).

## Packet
[brief](packet/brief.md) · [data boundary](packet/data-boundary.md) · [action-surface map](packet/action-surface-map.md) · [plan](packet/plan.md) · [gates](packet/gates.md) · [pre-mortem](packet/pre-mortem.md) · [evidence](packet/evidence.md) · [artifact](packet/artifact.md) · [audit note](packet/audit-note.md) · [transfer reflection](packet/transfer-reflection.md)

Also: [FRICTIONAL.md](FRICTIONAL.md) (honest log) · [SOURCES.md](SOURCES.md) · [STRANGER-RUN.md](STRANGER-RUN.md) (a stranger run on a second Mac on 2026-12-20, plus my earlier clean-clone self-test)
