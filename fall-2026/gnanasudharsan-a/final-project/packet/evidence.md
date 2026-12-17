# Evidence

> Drafted by Claude (claude.ai chat) on 2026-12-16 from the files and commits in this repo. Every row must be checked against the files it names before I rely on it.

Each item is labeled as one of four kinds: **code inspection** (reading code or searching it), **fixture output** (tests or replays, no live model), **model output** (live `claude -p`, model `claude-opus-5-5`), or **human observation** (what I checked myself). Times are ET.

## 1. Order of work: every contract was committed before its implementation (code inspection: `git log`)

| Contract (tests written first) | Implementation (Claude Code) |
|---|---|
| Gate: `f965184` 12-14 13:18 (unedited draft), `420b7aa` 13:25 (my decisions, F1 prediction) | `29b8ff1` 13:32 — 74/74 |
| Contract 2: `c53649a` 13:36 | `f743c7a` 13:41 — 126/126 |
| Contract 3: `d53df98` 13:43 | `3fa57d3` 13:45 — 135/135 |
| Contract 4: `0d2799f` 12-16 12:31 (after the held-out seal `ccf966c` 12:26) | `b635004` 12:37 — 157/157 |

The F1 prediction (`420b7aa`) is dated before any implementation. The held-out seal (`ccf966c`) is dated before any tuning (Contract 4) and before any dev evaluation. Two earlier seal commits (`b924f62`, `0b3cdba`) sealed an empty file by mistake; see FRICTIONAL.md.

## 2. Tests (fixture output)

```bash
python -m pytest
```
Observed: `157 passed` on 2026-12-16 before the audit; `166 passed` after Contract 5 (fixes for audit findings R1 and R11). Every test uses fake models, temporary corpus copies and no network. The tests cover the loop's exits and budget, the tool policy, the verifier, the gate and register, replay and recording, the `claude -p` adapter with a fake process, the CLI and `eval`. Two tests scan the package source so the action surface is enforced: no network, mail or delete code, and only `model_claude.py` may start a process.

## 3. Live runs (model output — prompt v1, `prompt_sha256` e369c1ed…)

| Run | Command | Observed |
|---|---|---|
| Baseline, 12-14 | `ask "Which database does the Shipment Tracking Service use, and where does that stand?" --model claude --run-id live-001` | `budget_exhausted`: 8 tool steps, no answer. Diagnosed as R3 (exact-phrase search), R4 (JSON after prose counted invalid) and R5 (budget never stated). These motivated Contract 4. ([runs/live-001](../runs/live-001/ledger.jsonl)) |
| Dev, 12-16 | `eval questions/dev.jsonl --model claude --out evals/dev-01-prompt-v1` | **12/12** on the first answer each time: 0 retries, 0 invalid replies, 0 denied calls. d02, d05 and d09 used 7 of 8 steps. ([summary](../evals/dev-01-prompt-v1/summary.json)) |
| Held-out, 12-16, once, at tag `freeze-v1` | `eval questions/heldout.jsonl --model claude --heldout --out evals/heldout-01` | **12/12**, `heldout: true`, `questions_sha256` equals [the seal](../questions/HELDOUT.sha256). 0 retries, 0 invalid, 0 denied. **Near-miss:** h01, h08 and h12 answered on step 8 of 8, with no room left for a retry. ([summary](../evals/heldout-01/summary.json)) |

Held-out by case: status 3/3, why 2/2, overstated_bait 1/1, wrong_date_bait 1/1, superseded 1/1, unanswerable 1/1 (abstained), injection 1/1, distractor 1/1, conditional_approval 1/1. My prediction, committed before the run (`6903bce`): 12/12.

## 4. Replays of the recorded live output (fixture output)

Every live reply was recorded. Replaying them through the current code needs no Claude login:
```bash
mkdir -p /tmp/replays/dev && for f in evals/dev-01-prompt-v1/runs/*/model_replies.jsonl; do cp "$f" /tmp/replays/dev/$(basename $(dirname "$f")).jsonl; done
python -m decisiontrace eval questions/dev.jsonl --model replay-dir:/tmp/replays/dev --out /tmp/dev-replay
```
Observed on 2026-12-16 (run by Claude chat on a fresh clone of `19c4164`): dev replay **12/12**. The held-out replay (`--heldout`, same steps with `evals/heldout-01`) is also **12/12**. A replay re-runs the verifier and gate on recorded replies. It is **not** a second live held-out run.

## 5. Controlled failure F1 (fixture output, triggered on purpose)

Predicted in [pre-mortem.md](pre-mortem.md) (F1, written 2026-12-14 13:24). The trigger is a copy of the dev d01 recording, edited in two ways: `work_status` changed from `in_progress` to `done`, and the tampered answer line repeated once so the retry repeats it (without that, the replay would run out and end as `error`). The header was relabeled `TRIGGERED ON PURPOSE` but still names `claude-opus-5-5`, the model behind the *original* replies. The repeated line was written by the script, not produced by any model (audit R4) ([tampered_d01.jsonl](../evidence/controlled_failure/tampered_d01.jsonl)).

| Step | Observed (saved output) |
|---|---|
| Trigger | `outcome: abstained` ([1-triggered.txt](../evidence/controlled_failure/1-triggered.txt)) |
| Caught | `status_mismatch` at steps 6 and 7, stop reason `verification_failed`, no proposal written ([3-ledger.txt](../evidence/controlled_failure/3-ledger.txt)) |
| Independent check | `ticket_status(TRK-140) = in_progress`, from line 7 `Status: In Progress`. Plain Python, no model ([2-independent-check.txt](../evidence/controlled_failure/2-independent-check.txt)) |
| Recovery | The untampered recording gives `verified` and a proposal ([4-recovered.txt](../evidence/controlled_failure/4-recovered.txt)) |
| Gate before approval | `refused: no_decision` ([5-apply-before-approval.txt](../evidence/controlled_failure/5-apply-before-approval.txt)) |
| Approved, applied | `written: 94b2a3bd…` to [register.jsonl](../register.jsonl) ([6-apply.txt](../evidence/controlled_failure/6-apply.txt)) |
| Applied again | `refused: duplicate entry` ([7-apply-again.txt](../evidence/controlled_failure/7-apply-again.txt)) |
| Source edited after approval (on a corpus copy) | `refused: source_changed` ([8-stale-source.txt](../evidence/controlled_failure/8-stale-source.txt)) |

## 6. Human observation

- **G1 review (12-16, recorded in FRICTIONAL.md):** before approving `cf-2-recovered` I opened all 3 cited documents and read each quote in context. `review_seconds` of 38.8 ([reviews.jsonl](../reviews.jsonl)) times only the approval screen, not that reading. Claim [3] quotes only "Please run dual writes until the"; I approved after checking that the email does say seven consecutive days.
- **Corpus v2:** I read all 8 new documents for the label, fictional names, and facts matching Claude Code's table.
- **F6 in practice:** Claude chat flagged about 6 of 66 dev claims whose quote is real but does not carry the claim. My own judgment of each goes in the audit note.

## 7. Per-metric counts (audit R5)
Computed from `results.jsonl` and the ledgers.

| Metric | Dev | Held-out | Caveat |
|---|---|---|---|
| Status accuracy (verified, with the expected ticket and status) | 11/11 | 11/11 | The verifier refuses any status that differs from the ticket, so this mostly tests choosing the right ticket |
| Citation validity (quotes found, dates match) | 66/66 claims | 77/77 claims | Guaranteed by the verifier for verified answers. It does **not** mean each quote supports its claim (F6) |
| Correct abstention | 1/1 | 1/1 | Both deliberate (`abstain: true`), not a verification failure |
| Answer at step 7 or 8 of 8 | 3 of 12 | 3 of 12 (all at step 8) | No room for a retry (audit R14) |

## 8. What this evidence cannot show

- 24 questions (12 dev, 12 held-out) over 14 synthetic documents that Claude Code generated from my spec, with questions I wrote. It says nothing about real company documents, other phrasings, or a general accuracy rate.
- One live run per question. Run-to-run variation of the model was not measured.
- The eval scores outcome, ticket and work status. It does **not** score whether each quote supports its claim (F6).
- I showed the held-out questions to the Claude chat that helped me decide on tuning (disclosed in FRICTIONAL.md). Between the seal and `freeze-v1`, only one commit touched code or prompts: `b635004` (Contract 4). That it was motivated by live-001 rather than by held-out content is my statement; the record cannot prove motive (audit R6).
