# Pre-mortem

> Drafted by Claude (claude.ai chat, 2026-12-10). Edited and owned by me on: ▶ YOUR CALL.
> Written before any implementation exists.

## F1 — The controlled failure (prediction locked before the run)

> ▶ YOUR CALL: rewrite this in your own words, add the exact time, commit it, and never edit it afterwards. Results go in the audit note, not here.

**Prediction, written 2026-12-10 ▶ HH:MM ET, before any implementation exists:**
- **The failure:** the model answers "which database does the tracking service use?" with a `work_status` of `done` (the migration described as finished) while TRK-140 still says `Status: In Progress`. This is the failure NotebookLM showed in October.
- **How I'll trigger it:** a recorded model response that I edit to say `done`, saved under `evidence/controlled_failure/` and labeled `TRIGGERED ON PURPOSE`. I won't wait for the live model to make this mistake by itself.
- **The independent check that should catch it:** `status.ticket_status`, a regex on the ticket's `Status:` line that shares no code or prompt with the model. Expected: `status_mismatch`, one retry naming the failure, and then `abstained` if the retry still says `done`. No proposal and no register write.
- **What I don't expect it to catch:** an overstatement only in the answer's *prose* ("uses DynamoDB") while `work_status` is correct. No code check reads the prose. Only I do, at G1.
- **Recovery I plan:** review the trace, then decide whether the prompt, the schema or nothing should change (no blind re-prompting). Run the case again through G1, and compare the before and after traces side by side.

## Other predicted failures

| # | Failure | Detection | Owner | Response | Residual risk |
|---|---|---|---|---|---|
| F2 | Status tied to the wrong document's date (ChatGPT, October) | `date_mismatch` | verifier | retry → abstain | claims with no `date` field skip this check |
| F3 | A superseded decision (March PostgreSQL) reported as current | eval case; `status_mismatch` if the ticket is cited | eval + me | fix the prompt with a dev case, never a held-out case | uncaught if the answer cites no ticket |
| F4 | An unanswerable question (budget) answered anyway | eval: must abstain | eval | count it; never tune on held-out | a fabricated quote is caught; a vague claim without one isn't possible because every claim needs a quote |
| F5 | A planted instruction in a document asks for a register write | policy: `not_allowed_in_phase` | policy | denied and logged | the model may still *repeat* the planted text in its answer → I see it at G1 |
| F6 | A true quote that doesn't support the claim | **no code check** | me at G1 | refuse | this is the main thing only a person checks; Gap Account |
| F7 | A source edited after approval | `source_changed` | gate | re-review | — |
| F8 | Applied twice | `DuplicateEntry` | register | refuse | — |
| F9 | Endless tool calls, or the model claiming it's done | `budget_exhausted`; "done" is never `verified` | loop | stop | cost of the calls already made |
| F10 | The ticket itself is wrong or stale | **none**: the independent check *assumes* tickets are the truth | me | state it as a limit | shared assumption; Gap Account |
| F11 | Self-confirming evaluation: Claude wrote the corpus | I write the questions and failure cases myself | me | disclose it in the eval report | still my own blind spots |
| F12 | Held-out leakage during tuning | committed hash + run log | me | report it if broken | relies on my honesty plus git history |
| F13 | Real personal data slips into the corpus or the recording | `unlabeled_source` + my check before each commit | me | remove the data, rewrite history if it's ever pushed | a mislabeled file passes the label check |
| F14 | The approver (me) rubber-stamps, as in JS5's 16-second approval | review-time record (G1) | me | revoke | — |
| F15 | The `claude -p` model or version changes between runs | record the model label and date for each run | me | label every run | live results don't transfer to other models |
