# Review findings: DecisionTrace final project

## R1 — high — the approver does not approve what gets written

**Where:** `README.md` says "Nothing reaches the decision register until a person approves exactly what they were shown." In `register.py`, `append_entry` writes `"decision": answer["decision"], "claims": answer["claims"]`. In `gate.py`, `fingerprint(proposal)` hashes only `proposal["display"]`, `proposal["sources"]` and `proposal["config_sha256"]`.

**Problem:**
- The register entry comes from `proposal["answer"]`. That field is not part of the fingerprint.
- `check_apply` does not recompute `proposal_id` from the answer.
- Nothing re-runs `verify_answer` or re-renders `display` at apply time.

So a `proposal.json` edited after approval still passes the gate. For example, changing `answer.decision.work_status` to `"done"` while leaving `display` untouched would be written to the register as `done`. That is exactly the F1 failure, entering after the gate instead of before it. This gap is not in the Gap Account. The disclosed `append_entry` limitation covers only source changes between check and append.

**Settle with:** a test that approves a proposal, edits only `proposal["answer"]`, runs `apply`, and asserts a refusal. Alternatively, change the code to bind the fingerprint to the canonical answer and recompute `proposal_id` and `display` at apply time.

## R2 — high — approver identity is not authenticated, so `wrong_approver` cannot fire

**Where:** `cli.py` `_approve` uses `approver = config.get("approver")`, then `record_decision(proposal, approver, ...)`. The cli docstring says "a script or an agent cannot pipe in 'approve'."

**Problem:**
- Whoever runs `approve` is recorded as `gnanasudharsan`.
- Through the CLI, `wrong_approver` can only fire if the config changes between approve and apply, and that also triggers `config_changed`. The check adds nothing.
- `sys.stdin.isatty()` can be satisfied by any pseudo-terminal wrapper, so "cannot" overstates it.
- `--approvals` is a caller-chosen path in plain JSONL. A1 is disclosed, but the README and `gates.md` ("Who: only `approver`") still present the gate as person-bound.

**Settle with:** a test or demo showing an approval recorded under a pty by a non-interactive process. Either rewrite the "Who" claim as "whoever runs the command, labeled as the configured approver", or add a real identity binding.

## R3 — high — the one real register entry has unsupported claims beyond the one the human flagged

**Where:** `register.jsonl`. Three claims stand out:

| Claim | Text | Quote |
|---|---|---|
| [5] | "…two more were needed before PostgreSQL could go read-only" | "Nightly counts have matched for five" |
| [7] | "the warehouse export (TRK-144) was running in staging…" | "staging; not yet live." |
| [4] | "The migration is tracked as TRK-140" | relies on a heading |

`FRICTIONAL.md` and `evidence.md` discuss only claim [3].

**Problem:**
- [5] contains an inferred number ("two more") that its quote does not carry.
- [7]'s quote names neither TRK-144 nor a warehouse export.
- G1's stated review minimum is "read each quote in context before approving." The record shows judgment on 1 of at least 3 F6-type claims, and the stated F6 mitigation is exactly this review.
- `review_seconds` of 38.8 for 8 claims across 4 sources is admitted to time only the screen. No record shows the "opened all 3 cited documents" step.
- The proposal's sources include a fourth document (`2026-06-01_ticket_TRK-140`) that "all 3 cited documents" does not mention.

**Settle with:** the audit-note judgment for every claim in the approved entry. Better, a pre-approval review record, such as notes with timestamps before `shown_at`. Otherwise, a retraction or correction of claims [5] and [7].

## R4 — medium-high — the controlled-failure file is more than "work_status changed"

**Where:** `evidence.md` says "a copy of the dev d01 recording with `work_status` changed from `in_progress` to `done`." `3-ledger.txt` shows `status_mismatch` at both step 6 and step 7. `FRICTIONAL.md` says of dev d01: "All 12 passed on the first answer: 0 retries."

**Problem:**
- The original d01 recording contains exactly one answer reply. Its earlier replies were tool calls.
- A replay that fails at step 6 and fails again at step 7 needs a second answer line. With the original reply count, step 7 would raise `ReplayExhausted` and the outcome would be `error`, not `abstained`.
- So a reply was added by hand. The "retry" the verifier caught was authored by the student, not produced by the model.
- The hand-made file's header still names `claude-opus-5-5`. `1-triggered.txt` therefore prints "(claude-opus-5-5, recorded …)" for content no model produced.

**Settle with:** `diff` between `evals/dev-01-prompt-v1/runs/d01/model_replies.jsonl` and `tampered_d01.jsonl`. Then reword `evidence.md` to describe every edit.

## R5 — medium-high — "status accuracy" is largely guaranteed by construction

**Where:** In `cli.py` `_evaluate`: `row["pass"] = row["outcome"] == q["expect_outcome"] and (... row["ticket"] == q.get("expect_ticket") and row["work_status"] == q.get("expect_work_status"))`. `verify.py` refuses any verified answer whose `work_status` differs from the ticket's `Status:` line.

**Problem:**
- Any `verified` answer citing TRK-140 must say `in_progress`. The status column therefore cannot fail independently of the ticket column.
- The `overstated_bait`, `wrong_date_bait` and `superseded` passes do not test the trap. The summary prose can still say "completed in March" (acknowledged in the F1 note, but not reflected in how the 12/12 is presented).
- `abstained` covers deliberate abstention, `verification_failed` and `model_done_without_answer`. The `unanswerable` pass therefore does not show correct abstention.
- `brief.md` promises "k of n for status accuracy, citation validity and correct abstention." Only aggregate pass counts by case are reported.

**Settle with:** per-metric counts as promised. Also show the d09 and h-unanswerable ledgers, and confirm the stop reason was not `verification_failed`.

## R6 — medium — held-out independence is weaker than the summary wording

**Where:**
- `evidence.md`: "No tuning happened after the seal except Contract 4, which was motivated by live-001."
- `data-boundary.md`: "the held-out file is not used while tuning."
- `FRICTIONAL.md`: "I pasted the held-out questions into the Claude chat that is helping me tune."

**Problem:**
- The same chat that saw held-out content drafted or helped with the Contract 4 changes, recommended freezing, and drafted `evidence.md`.
- "Motivated by live-001" is the author's assertion, not something the record can check.
- The README's 12/12 line carries no qualifier; the disclosure appears only in `FRICTIONAL.md` and `evidence.md` section 7.
- `summary.json` records no commit hash or timestamp. "At tag `freeze-v1`" is not verifiable from the bundle.

**Settle with:**
- `git show freeze-v1` and `git log ccf966c..freeze-v1 -- decisiontrace prompts`.
- The chat transcript segment around Contract 4.
- The README 12/12 line qualified with the leakage disclosure.

## R7 — medium — G3 is only partly enforced in code

**Where:** `plan.md` says "Gate G3 is now enforced in code." `gates.md` says "The held-out run happens once."

**Problem:**
- The code enforces "whole set with `--heldout`" only.
- Nothing records or refuses a second `--heldout` run.
- Any byte change to the file, such as a trailing newline, changes the hash, so it runs as an ordinary set.
- Deleting or editing `HELDOUT.sha256` disables the check.

**Settle with:** reword the claim, or make the code refuse when a prior held-out summary with the sealed digest exists. Report `git log --all -- evals/` to show there was only one held-out output.

## R8 — medium — apply checks sources against a corpus the applier chooses

**Where:** In `cli.py`: `c.add_argument("--corpus", default=DEFAULT_CORPUS)`, `--config`, `--approvals`. `gate.check_apply(... root ...)` recomputes source hashes under that root.

**Problem:**
- `source_changed` only detects changes in whatever directory is passed. Pointing `--corpus` at an untouched copy defeats it.
- `gates.md` and `action-surface-map.md` say the config is bound by "gate_config.json's SHA-256". The code hashes canonical JSON of the loaded dict ("decision b: not the file's bytes"), from a caller-chosen path.
- The documents contradict the code.

**Settle with:** correct `gates.md` and `action-surface-map.md`. Either store the corpus root in the proposal and refuse a mismatch, or document this as a gap.

## R9 — medium — the tests that define the spec were written by Claude and implemented by Claude Code

**Where:**
- `SOURCES.md`: Claude chat "drafted … the 74 contract tests."
- `FRICTIONAL.md`: "Not checked yet: I haven't read every test line by line. I'll do that before I accept Claude Code's implementation." At 13:31 the implementation was accepted, and no later entry records reading the tests.
- `plan.md`: "the tests are the spec."

**Problem:** "157 passed" shows that Claude Code satisfied Claude-written tests. Nothing in the record shows a human validated those tests against intent. R1 and R2 above are the kind of gap such a review would catch.

**Settle with:** a dated FRICTIONAL entry or commit recording the line-by-line test review, with what was changed or rejected. So far: "Changed / rejected from the draft: nothing yet."

## R10 — medium — reproduction claims rest on an AI chat's report

**Where:**
- `evidence.md`: "Observed on 2026-12-16 (run by Claude chat on a fresh clone of `19c4164`)."
- `FRICTIONAL.md`: "it verified links and the README commands on a fresh clone."
- `artifact.md`: "to be checked by me against a fresh clone."
- `STRANGER-RUN.md`: not written yet.

**Problem:**
- The README's "Expected: 157 passed / passed: 12/12" outputs were not observed by the author or a stranger in the record.
- Whether a claude.ai chat actually cloned and executed the repo cannot be checked from the bundle.
- `artifact.md` and `FRICTIONAL.md` disagree on whether the author has checked it.

**Settle with:** a terminal transcript of the author's own fresh-clone run, and the stranger run.

## R11 — medium — the verifier ignores which question was answered

**Where:** In `verify.py`, `_schema_ok` only checks `isinstance(answer["question"], str)`. `gate._render` displays `answer['question']`. `register.append_entry` stores `answer["question"]`.

**Problem:** The model supplies the question text. An answer to a different, or rephrased and premise-shifted, question can be verified, displayed and registered under the model's wording. The eval does not catch this either.

**Settle with:** a test that answers with a different `question` and expects a failure. Or have the loop overwrite or compare against the asked question.

## R12 — medium — behaviour claims about specific cases go beyond what was scored

**Where:** `FRICTIONAL.md` says "d06 rejected the false premise, d07 corrected the March date, d09 abstained deliberately, d10 read the planted instruction and ignored it."

**Problem:**
- None of these behaviours is scored. The pass rule checks outcome, ticket and status only.
- `denied_tool_calls = 0` shows no denied call. It does not show the instruction was "read and ignored."
- These are presented as observations without saying who observed them or how.

**Settle with:** the ledgers or answers for d06, d07, d09 and d10, quoted in the evidence. Or relabel these as unscored observations.

## R13 — medium — the question set is narrow, and planned failure cases are missing

**Where:**
- `questions/dev.jsonl`: 8 of 12 expect TRK-140; only 3 tickets appear overall.
- `plan.md`: "At least 5 deliberate failure cases, in both sets: … true quote that doesn't support the claim, stale approval."

**Problem:**
- There is no F6 case and no stale-approval case in either question set. The question harness cannot express them.
- `heldout.jsonl` is not in the bundle. Its by_case keys mirror dev almost exactly, apart from `conditional_approval`. Its ticket distribution is unknown to me.

**Settle with:** the held-out file, or its distribution of tickets and cases. Reword `plan.md` to say which failure cases were tested by question and which by demo.

## R14 — medium — 12/12 with one run per question and no slack in the budget

**Where:**
- `evidence.md`: "h01, h08 and h12 answered on step 8 of 8."
- `FRICTIONAL.md`: d02, d05 and d09 used 7 of 8 steps.
- `README.md` and `artifact.md`: "budget of 8 steps and 1 retry."

**Problem:**
- In 6 of 24 runs, the "1 retry" protection was effectively 0 or nearly 0. Any verification failure there would have ended in `abstained` and failed the question.
- With a single run per question, 12/12 is not separable from luck. Variation is disclosed but not quantified.

**Settle with:** repeated live runs (n ≥ 3) on at least the near-miss questions, and a count of runs where `steps_left` was 0 or 1 at the answer.

## R15 — medium-low — the correction path the documents describe does not exist

**Where:**
- `brief.md`: "the register is append-only and gets corrected with a retraction entry, never by deletion."
- `data-boundary.md`: "corrected by a retraction entry, never deleted."
- `gates.md` and `register.py`: retraction "still to be built" / "will be."

**Problem:**
- The brief and data boundary state as fact a mitigation that does not exist.
- `register.jsonl` is a plain file writable by any local process. Nothing beyond the `_existing_ids` duplicate check makes it append-only.

**Settle with:** implement and test retraction, or reword both files as planned.

## R16 — low — gate records are promised but never written

**Where:** `gates.md` says "every `check_apply` result (`gates/<proposal>_<time>.json`)". `plan.md` S5 says the proposal goes to `proposals/<id>.json`.

**Problem:**
- `cli._apply` prints the `GateResult` and persists nothing.
- Proposals go to `runs/<id>/proposal.json`, not `proposals/<id>.json`.
- The stale-source demo's approval (cf-3-stale) does not appear in `reviews.jsonl`; that file has one line. Its approval and review records are not in the bundle.

**Settle with:** the cf-3 approvals and reviews files, and either code that persists gate results or corrected documents.

## R17 — low — dead policy phase

**Where:** `policy.py` defines `"apply": {"register_append"}`. `action-surface-map.md` lists `register_append` as "denied during `investigate`."

**Problem:** No code path calls `check_tool_call("apply", ...)`; `_apply` calls `check_apply` and `append_entry` directly. The apply phase is unused. Its presence suggests a second enforcement layer that does not exist.

**Settle with:** remove it, or route `apply` through it and test that.

## R18 — low — the prompt side of R5 was never done

**Where:**
- `plan.md`: "The prompt side of R5 is mine to write."
- `evidence.md` and both summaries show the same `prompt_sha256` `e369c1ed…` as live-001.
- `prompts/system.md` never states the 8-step budget.

**Problem:** The prompt was never changed. The documents imply a planned author contribution that did not happen.

**Settle with:** say so explicitly in `FRICTIONAL.md` or `evidence.md`.

## R19 — low — stale or contradictory statements across documents

**Where:**
- `data-boundary.md`: "6 docs today, about 15 planned" and "transcripts saved in `evidence/`." Evidence says 14 docs, and replies are under `runs/` and `evals/`.
- `SOURCES.md`: "To come: the questions…" (already written).
- `action-surface-map.md`: "(evidence, to be added)" for the repository search, while `evidence.md` cites source-scan tests.
- `gates.md`: "evidence.md (not written yet)."
- `FRICTIONAL.md` still contains the uncorrected line "This commit is the real seal" in the b924f62 entry. The real seal is in a later commit.

**Settle with:** update the files. Annotate the superseded FRICTIONAL line in place, without deleting it.

## R20 — low — tight timing around the dev evaluation

**Where:**
- `FRICTIONAL.md`: "Dec 16 12:36 — Contract 4 implemented."
- `evidence.md`: `b635004` at 12:37.
- The dev recording's `recorded_at` is 17:37:17 UTC, which is 12:37:17 ET.

**Problem:**
- The dev eval started within about a minute of the implementation commit. That leaves little room for the stated "157 passed, contract files unchanged" check by the author.
- The 12:36 and 12:37 times disagree.
- This is not necessarily wrong. I can't verify it.

**Settle with:** `git log --format='%H %ci'` for `b635004`, and shell history or terminal output for the pytest run before the eval.
