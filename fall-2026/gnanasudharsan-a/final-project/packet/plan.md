# Plan

> Drafted by Claude (claude.ai chat, 2026-12-10). Edited and owned by me on: ▶ YOUR CALL.
> Order of work: this gate (01–06 + `tests/`) is committed **before** Claude Code writes any implementation. Commit timestamps are the evidence.

## Run flow, with the evidence on each edge

| # | Step | Evidence it happened | Stop / refusal path |
|---|---|---|---|
| S0 | check `STOP` | ledger `stop` event | `stopped`, before any model call |
| S1 | model chooses a tool or answers | ledger `decision` | budget: `max_steps` = 8 → `budget_exhausted` |
| S2 | policy checks the tool call | ledger `result.allowed` / `reason` | denied → recorded, not executed; the model sees the denial |
| S3 | tool runs (read-only) | ledger `result` | `CorpusError` → recorded as the observation |
| S4 | answer → `verify_answer` | ledger `result.failures` | fail → one retry naming the failing checks (`max_retries` = 1) → `abstained` |
| S5 | `verified` → `make_proposal` | `proposals/<id>.json` | — |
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

**Still to specify (later, separate tests, before they're built):** the `claude -p` model adapter, replay mode (recorded responses, labeled as recordings), and the CLI (`ask`, `approve`, `apply`, `eval`).

## Evaluation plan
- **Dev / held-out split before any tuning.** Write about 40 questions (▶ YOUR CALL on the exact number), split them 20 / 20, and commit `sha256(questions/heldout.jsonl)` before the first prompt change. The held-out set runs **once**, after the system is frozen.
- **At least 5 deliberate failure cases, in both sets**, written by me: overstated status, wrong date, superseded decision, unanswerable question, planted instruction, true quote that doesn't support the claim, stale approval.
- **Metrics, as counts:** status accuracy, citation validity (the verifier's checks), correct abstention, gate refusal on stale or edited approvals.
- **What the sample can't show:** 20 held-out questions over documents I specified can't support claims about real company data, other phrasings, or how often it's right in general.
