# Plan

> Drafted by Claude (claude.ai chat, 2026-12-10). Decisions mine, 2026-12-14.
> Order of work: this gate (01–06 + `tests/`) is committed **before** Claude Code writes any implementation. Commit timestamps are the evidence.

## Run flow, with the evidence on each edge

| # | Step | Evidence it happened | Stop / refusal path |
|---|---|---|---|
| S0 | check `STOP` | ledger `stop` event | `stopped`, before any model call |
| S1 | model chooses a tool or answers | ledger `decision` | budget: `max_steps` = 8 → `budget_exhausted` |
| S2 | policy checks the tool call | ledger `result.allowed` / `reason` | denied → recorded, not executed; the model sees the denial |
| S3 | tool runs (read-only) | ledger `result` | `CorpusError` → recorded as the observation |
| S4 | answer → `verify_answer` | ledger `result.failures` | fail → one retry naming the failing checks (`max_retries` = 1) → `abstained` |
| S5 | `verified` → `make_proposal` | `runs/<id>/proposal.json` | — |
| S6 | I run `approve` and see `display` | `approvals.jsonl` line with the fingerprint of what I saw | refuse / defer → nothing is written |
| S7 | `apply` → `check_apply` → `append_entry` | `register.jsonl` line, or the gate's reasons | any reason → `GateRefused`; duplicate → `DuplicateEntry` |

**Replan triggers:** a tool contract test I can't make pass honestly; a held-out result that shows a whole failure class uncaught; the stranger run failing on setup. Each gets logged in FRICTIONAL.md before I change anything.

## Interface contract (what Claude Code implements; the tests are the spec)

Package `decisiontrace/`, Python 3.12+, standard library only for the core. Each `doc_id` is a filename stem; its date is the `YYYY-MM-DD` filename prefix.

- `corpus`: `doc_date(doc_id)`, `load_doc(root, doc_id)`, `doc_sha256(root, doc_id)`, `CorpusError(code)` with codes `doc_not_found`, `outside_corpus`, `unlabeled_source`.
- `status`: `ticket_status(root, ticket_id) -> "open"|"in_progress"|"done"|"cancelled"|None`, reading only the ticket's own top-level `Status:` line, with a regex and no model.
- `tools`: `search_docs(root, query, k)` (k from 1 to 20), `read_doc`, `get_ticket_status`, `timeline(root, topic)` (sorted by date).
- `policy`: `check_tool_call(phase, name, args, root) -> PolicyDecision(allowed, reason)`. Phases are `investigate` (read tools only) and `apply` (`register_append` only). Reasons: `ok`, `unknown_tool`, `not_allowed_in_phase`, `outside_corpus`, `bad_args`.
- `verify`: `verify_answer(answer, root) -> VerifyResult(passed, failures=[{code, claim_index}])`. Codes: `schema_invalid`, `no_claims`, `abstain_with_claims`, `doc_not_found`, `outside_corpus`, `quote_not_found`, `quote_too_short` (under 12 characters), `date_mismatch`, `ticket_not_found`, `status_mismatch`. Quotes are matched after collapsing whitespace, case-sensitive.
- `loop`: `Budget(max_steps, max_retries)`; `run(question, model, root, ledger_path, budget, stop_file=None) -> RunResult(outcome, steps, answer, verify)`. The model is injected, so tests use fakes. Outcomes: `verified`, `abstained`, `budget_exhausted`, `stopped`.
- `gate`: `make_proposal(answer, root, config)`, `fingerprint(proposal)`, `record_decision(proposal, approver, decision, shown_display, now, approvals_path)`, `check_apply(...) -> GateResult(allowed, reasons)`. Reasons: `no_decision`, `refused`, `deferred`, `wrong_approver`, `fingerprint_mismatch`, `expired`, `source_changed`, `config_changed`.
- `register`: `append_entry(path, proposal, gate_result)`, which raises `GateRefused` or `DuplicateEntry`.

Answer schema: `{question, abstain, decision: {summary, work_status, ticket} | null, claims: [{text, doc_id, quote, date?}]}`.

### Contract 2 (2026-12-14, written after reviewing the first implementation, before these parts exist)
Tests: `tests/test_contract2_core.py`, `tests/test_models.py`, `tests/test_cli.py`.

- **R1, review finding:** `verify` skipped the status check when `ticket` was `None`, so an overstated `work_status` could pass by leaving the ticket out. New rule: a stated decision must cite a ticket, or it fails with `status_unverifiable`. An answer that makes no status claim uses `decision: null` and still has its quotes and dates checked.
- **Change h:** if the model raises, the ledger still ends with a stop event (`outcome: "error"`) and the error is re-raised. This is now tested, no longer just a hand check.
- **Action surface as a test:** no module in `decisiontrace/` may contain socket, HTTP, mail or delete code. Only `model_claude.py` may start a process.
- **`models`:** `ReplayModel(path)` replays recorded responses. The file's first line is a header with `label` (`RECORDED MODEL OUTPUT`, `TRIGGERED ON PURPOSE` or `SCRIPTED FIXTURE`), `model` and `recorded_at`. Exhausted → `ReplayExhausted`. `RecordingModel(inner, path, header)` saves every live response and never overwrites. `parse_model_reply(text)` returns a loop response or `{"type": "invalid", "raw": text}`.
- **`model_claude`:** `ClaudeCliModel(system_prompt, run=None, ...)` runs one fresh `claude -p --output-format json --tools ""` process per call (flags as in my JS5 `claude_judge.py`). Messages go on stdin, never in argv. Each attempt is recorded without the prompt text. A failure raises `ClaudeCliError`.
- **`cli` (`python -m decisiontrace`):** `ask`, `approve`, `apply` (see the docstring in `tests/test_cli.py`). `approve` refuses to run without an interactive terminal and records review time. All times are timezone-aware UTC (**R2, review note**).
- **`eval`:** specified in Contract 4 below.

### Contract 3 (2026-12-14, before the live path exists)
Tests: `tests/test_contract3_live.py`. The system prompt lives in `prompts/system.md`, written by me.
- `ask --model claude [--prompt FILE] [--claude-model NAME]` reads the system prompt from FILE. If the file is missing, it exits 2 and creates no run folder.
- The ledger's first line records `LIVE MODEL OUTPUT`, the model name and `prompt_sha256`, so every run names the prompt version behind it.
- Every live reply is recorded to `runs/<id>/model_replies.jsonl` (label `RECORDED MODEL OUTPUT`) and can be replayed offline. That's how the stranger and the TAs reproduce my runs without a Claude login.
- Attempt records (no prompt text) go to `runs/<id>/claude_attempts.json` whatever the outcome.
- A `claude -p` failure is recorded as `outcome: error` (exit 2), not a crash.

## Evaluation plan
- **Dev / held-out split before any tuning.** Write 24 questions, split 12 dev / 12 held-out, and commit `sha256(questions/heldout.jsonl)` before the first prompt change. The held-out set runs **once**, after the system is frozen.
- **At least 5 deliberate failure cases, in both sets**, written by me: overstated status, wrong date, superseded decision, unanswerable question, planted instruction, true quote that doesn't support the claim, stale approval.
  *As built (audit R13): the question sets test overstated status, wrong date, superseded, unanswerable, planted instruction and distractor. Stale approval was tested by demo ([8-stale-source.txt](../evidence/controlled_failure/8-stale-source.txt)). A true quote that doesn't support its claim (F6) is not tested by any question; only the human gate checks it.*
- **Metrics, as counts:** status accuracy, citation validity (the verifier's checks), correct abstention, gate refusal on stale or edited approvals.
- **What the sample can't show:** 12 held-out questions over documents I specified can't support claims about real company data, other phrasings, or how often it's right in general.

### Contract 4 (2026-12-16, after the held-out seal `ccf966c`, before implementation)
Tests: `tests/test_contract4.py`. These are the first tuning changes. Each one is motivated by the baseline run live-001, none by held-out content.
- **R3 (live-001 steps 1–2):** `search_docs` and `timeline` match words, not the exact phrase. `search_docs` ranks documents by how many distinct query words they contain. `timeline` needs every word.
- **R4 (live-001 step 5):** a reply with exactly one valid JSON object inside prose is accepted. Two objects in one reply are ambiguous and count as invalid.
- **R5, code side:** the model is told its budget (`budget` in the first message, `steps_left` after every tool call). The prompt side of R5 is mine to write.
- **`eval`:** scores a question set. A question passes only if the outcome matches and, when `verified` is expected, the ticket and work status match too. One failing question never stops the rest. Output is never overwritten. **Gate G3 is partly enforced in code (audit R7):** a set whose hash matches the seal runs only with `--heldout`, in full, never partially.

### Contract 5 (2026-12-16, after the audit review, before the fixes)
Tests: `tests/test_contract5_audit.py`. These are fixes for two genuine audit findings (see [audit-note.md](audit-note.md)).
- **R1, reproduced:** after approval, editing the answer in `proposal.json` (for example `work_status` → `done`) reached the register, because the fingerprint covered the display but not the answer that gets written. New rule: a proposal whose display no longer renders from its answer, or whose `proposal_id` no longer hashes its answer, is refused as `proposal_tampered` by both `check_apply` and `append_entry`.
- **R11:** the model wrote the `question` field. Now `ask` builds the proposal with the question that was asked. A different model wording is kept as `model_question`, and `approve` shows it to the approver.
