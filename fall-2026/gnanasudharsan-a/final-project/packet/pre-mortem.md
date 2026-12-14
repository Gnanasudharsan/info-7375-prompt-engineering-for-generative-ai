# Pre-mortem

> Drafted by Claude (claude.ai chat, 2026-12-10). Decisions mine, 2026-12-14.
> Written before any implementation exists.

## F1 — The controlled failure (prediction locked before the run)

**Prediction, written by me on 2026-12-14 at 13:24 ET, before any implementation exists. Not to be edited after it's committed; results go in the audit note.**

1. Failure: DecisionTrace reports that the TRK-140 migration is completed even though it is still in progress.
2. Trigger: Manually change the model's response from "In Progress" to "Done" instead of waiting for a live hallucination.
3. Independent check: The `ticket_status` check compares the generated status with the original ticket status without relying on the model's judgment.
4. Recovery: Reject the incorrect output, verify the original ticket, correct the status, rerun the validation, and manually review the result before approving it.

*Limit noted in Claude's draft, which I accept: no code check reads the answer's prose. If `work_status` is correct but the prose says "uses DynamoDB", only I can catch it, at gate G1.*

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
