# FRICTIONAL — honest log

> Write entries as things happen, with commit hashes. Never backfill invented struggle.

## 2026-12-10 — the gate drafted
- Claude (claude.ai chat) drafted the six pre-build documents and 74 contract tests before any implementation existed. I didn't commit them that day.

## 2026-12-14 — the gate committed, twice
- **13:18 — committed Claude's unedited draft by accident (`f965184`).** I pasted a whole command block. The `grep` check for ▶ failed silently in zsh (the unquoted `*.md` was treated as a filename pattern), so the commit went through with 23 open ▶ decisions, including the F1 prediction.
- **Second paste:** I hit a `quote>` prompt. zsh doesn't treat `#` as a comment, so the apostrophe in "FRICTIONAL's" opened a quote. Fixed with Ctrl+C. Lesson: run commands one at a time and read each output.
- **My decisions, given in chat:** I accepted the proposed defaults (approver `gnanasudharsan`, 24-hour expiry, review minimum, 24 questions split 12/12). I did not submit Update 1.
- **F1 prediction:** written by me (see `packet/pre-mortem.md`) before any implementation exists.
- **Checked:** ran `python -m pytest`: 59 failed, 15 errors, all `ModuleNotFoundError: No module named 'decisiontrace'` (expected, since no implementation exists).
- **Not checked yet:** I haven't read every test line by line. I'll do that before I accept Claude Code's implementation.
- **Changed / rejected from the draft:** nothing yet.
- **Commits:** `f965184` (unedited draft) · second gate commit: (hash after push)
- **13:28 — Claude Code's implementation plan.** Accepted defaults a–g. Modified h: a model error must still write a stop event. Accepted the `append_entry` gap (it trusts the GateResult it is given) as a documented limitation for the Gap Account.
- **13:31 — implementation (`29b8ff1`).** Claude Code built `decisiontrace/` module by module. I re-ran the checks myself: 74 passed, no diff in tests/packet/corpus/config, forbidden-call grep empty. Claude Code also added two checks I didn't ask for (a GateResult must match its proposal; duplicate ticket files → None). I accepted both. I forgot to stage this file in that commit.
- **Review of `29b8ff1` (with Claude chat):** found **R1**. `verify.py` only checks `work_status` when a ticket is cited, so an answer with `work_status: "done"` and `ticket: null` passes. That's the F1 failure getting through by leaving the ticket out. **R2:** `check_apply` compares the stored approval time with `now`; mixing timezone-aware and naive times would crash, so the CLI must use UTC-aware times.
- **Contract 2:** tests for R1, change h, the action surface, replay and recording, the `claude -p` adapter, and the CLI, committed before any of them is implemented. Against the current code: 86 passed, 36 failed (35 missing modules + R1).
- **13:40 — Contract 2 implemented (Claude Code).** I re-ran the checks myself: 126 passed (122 + 4 action-surface checks for the new modules), contract files unchanged. R1 fixed in verify.py. Accepted the deviations: no up-front `which` lookup (shutil is banned), temp folders kept as in JS5, `--model claude` refuses until the system prompt is specified, ledger starts with a model-label line. Not verified yet: no real `claude -p` call, `approve` not run from a real terminal.
- **13:45 — Contract 3 implemented (Claude Code), only cli.py changed.** Chose: --prompt / --claude-model with a replay model is a usage error, so a replay can never look like it came from a prompt. Re-ran the checks myself before committing.
- **First live run, prediction (before running):** I expect outcome ___ because ___.
- **Correction to the line above:** I did not fill in a prediction before live-001; the blanks were committed empty. Not backfilling.
- **live-001 diagnosis (prompt v1, sha e369c1ed):** budget_exhausted, 8 tool steps, no answer. R3: search_docs/timeline match the exact phrase, so "Shipment Tracking Service database" returned nothing (steps 1-2 wasted). R4: step 5 was prose + JSON ("Continue reading later docs." then a valid tool call); the parser only takes pure or fenced JSON, so it counted as invalid. R5: the prompt never states the 8-step limit; the model read every document. No fixes until the held-out set is sealed.
- **13:53 — corpus v2:** Claude Code generated 8 docs from my approved spec (threads B and C, 3 traps). I read all 8: labels present, people and vendors fictional, facts match its table. ticket_status: TRK-140 in_progress, TRK-160 done, OPS-31 cancelled.
- **Dec 16 — seal redone:** commit b924f62 sealed an EMPTY heldout.jsonl (sha e3b0c442..., the empty-file hash) because I pasted the whole block before writing the questions. This commit is the real seal: questions written by me, no tuning has happened yet.
- **Correction:** commit 0b3cdba also sealed an empty heldout.jsonl; its message and my FRICTIONAL line wrongly said the questions were written. They were not. I wrote all 24 on Dec 16 with questions/write_questions.py (it only formats my typed questions as JSON). The next commit is the real seal, before any tuning.
- **Disclosure:** I pasted the held-out questions into the Claude chat that is helping me tune. Mitigation: every tuning change must cite the dev case that motivated it; no change may be justified by held-out content. Recorded as a limit on the held-out result.
- **Dec 16 12:36 — Contract 4 implemented (Claude Code):** 157 passed, contract files unchanged. Accepted extras: error field on error rows; results.jsonl written as it goes; catch-all per-question errors (known limit: a code bug appears as an error row, not a crash). Agreed change: two fenced JSON objects in one reply are now invalid.
