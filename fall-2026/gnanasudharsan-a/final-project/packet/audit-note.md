# Audit note

## 1. Predictions, written by me before the review (2026-12-16)
1. **Evaluation limitation:** I expect the reviewer to question whether 12/12 on both datasets demonstrates general reliability. The datasets are small, use synthetic documents, and the held-out questions were exposed to the AI assistant helping with development.
2. **Verifier limitation:** I expect the reviewer to identify that checking whether a quote exists in a document does not prove that it supports the entire claim. Claim [3] during my controlled failure recovery demonstrated this limitation.
3. **Process limitation:** I expect the reviewer to question my initial empty held-out seal and the independence of the question-writing process. Although the seal was corrected before tuning, I wrote both question sets myself and then showed the held-out set to the Claude chat helping me, which limits the strength of the evaluation.

*Correction made before committing: my first draft of prediction 3 wrongly said the questions were drafted with ChatGPT. I wrote all 24 myself.*

## 2. The review
- **Reviewer:** `claude -p` in a fresh session with every tool disabled and no repo access, given only a text bundle of 39 files (README, packet, logs, code, eval summaries). Run 2026-12-16 and saved unedited: [review-claude-2026-12-16.md](../evidence/audit/review-claude-2026-12-16.md). Its instructions are in [reviewer_prompt.md](../evidence/audit/reviewer_prompt.md), drafted by Claude chat; the bundle is [bundle.md](../evidence/audit/bundle.md).
- **Checking the findings:** Claude chat checked each finding against the code and files, and reproduced R1 by running it. Each verdict below is mine.

> Verdicts drafted by Claude chat from those checks. I read each one and changed nothing (2026-12-16).

## 3. Findings and my verdicts

| # | Finding (short) | Verdict | Basis / what I did |
|---|---|---|---|
| **R1** | The approver doesn't approve what gets written: the fingerprint covers the display, not the answer written to the register | **Genuine, critical. Fixed.** | Reproduced: after approval, editing `answer` in `proposal.json` to `done` / "MIGRATION COMPLETE" was written to the register. Contract 5 tests (`afe5170`) came before the fix (`00b4b8f`). Now refused as `proposal_tampered` by `check_apply` and `append_entry`. My real register entry was checked and is intact (its display renders from its answer). |
| R2 | The approver's identity isn't authenticated; `wrong_approver` can barely fire | Genuine | Reworded in [gates.md](gates.md); in the Gap Account |
| R3 | The approved entry has more fragment-quote claims ([4], [5], [7]) than the one I judged | Partly genuine | The claims are true: the sync note says "two more needed" (line 11) and "not yet live" (line 14). But the quotes are fragments, and my written judgment covered only [3]. "All 3 cited documents" is accurate: the 4th source is the ticket, which no claim cites. My judgment of every claim is in section 4. |
| R4 | The controlled-failure file has more edits than "work_status changed" | Genuine (wording) | The file's own header disclosed the repeated line; [evidence.md](evidence.md) didn't. Now reworded there. |
| R5 | Status accuracy is largely guaranteed by construction | Partly genuine | The status check is enforced by the verifier, so eval mostly tests ticket choice. d09 and h09 were deliberate abstentions (`abstain: true`), so that part is a false positive. Per-metric counts added to evidence.md §7. |
| R6 | Held-out independence is weaker than the wording | Partly genuine | Only `b635004` touched code or prompts between the seal and `freeze-v1`; my motive can't be proved. The README's 12/12 line now carries the caveat. |
| R7 | G3 is only partly enforced in code | Genuine | Reworded in gates.md and plan.md: "run once" rests on git history |
| R8 | `apply --corpus` is chosen by the caller; docs misstate the config hash | Genuine | Docs corrected; the corpus choice is in the Gap Account |
| R9 | Claude wrote the tests and Claude Code implemented them; no record of my line-by-line test review | Genuine | The record shows no line-by-line review of the contract tests before I accepted the first implementation, and R1 is the kind of gap such a review should have caught. |
| R10 | Reproduction claims rest on an AI chat's report | Genuine | Partly settled: my clean-clone self-test (2026-12-16) and Rithika Sankar Rajeswari's run on her own Mac (2026-12-20) both reproduced every expected result, with transcripts in `evidence/`. Hers used a script built from the README's commands, not the README itself. |
| R11 | The model writes the `question` field | **Genuine. Fixed.** | Contract 5: the proposal uses the asked question; a different model wording is kept as `model_question` and shown at approval. All 28 recorded answers had echoed the question exactly. |
| R12 | Behaviour claims about d06, d07, d09 and d10 aren't scored | Genuine | Relabeled in FRICTIONAL.md as unscored observations read by Claude chat |
| R13 | Narrow question set; F6 and stale approval not in the questions | Genuine | Held-out: 8 of 12 on TRK-140. plan.md now says which cases were tested by question, by demo, or not at all |
| R14 | One run per question, no slack in the budget | Genuine (already disclosed) | 6 of 24 answers came at step 7 or 8. Variance not measured; in the Gap Account |
| R15 | The retraction path doesn't exist | Genuine | brief.md and data-boundary.md reworded as planned, not built |
| R16 | Gate records promised but not written | Partly false positive | The cf-3 approval records exist (`evidence/controlled_failure/stale-*.jsonl`) but weren't in the bundle. The paths in the docs were wrong; corrected. |
| R17 | The policy's `apply` phase is unused | Genuine (low) | Documented in action-surface-map.md; left in place |
| R18 | The prompt side of R5 was never done | Genuine | Deliberate: I froze at prompt v1 because no dev case failed (FRICTIONAL, `9c0e39e`). Should have said so plainly. |
| R19 | Stale statements across documents | Genuine | Fixed in data-boundary.md, SOURCES.md and action-surface-map.md; the superseded FRICTIONAL line is annotated in place, not deleted |
| R20 | The dev eval started about a minute after the implementation commit | Cannot settle from the record | No terminal output from my own pytest run before the eval was saved. The FRICTIONAL line records "157 passed" without a saved transcript. |

## 4. Every claim in the approved register entry (cf-2-recovered), judged by me
| Claim | Quote carries it? | Document supports it? | My judgment |
|---|---|---|---|
| [1] reversed in May | yes | yes | supported |
| [2] approved on 2026-05-20 | yes | yes | supported |
| [3] seven consecutive days | **no** (fragment) | yes (email) | true, weakly cited |
| [4] tracked as TRK-140 | partly (heading) | yes | supported |
| [5] five days matched, two more needed | **no** (fragment) | yes (sync line 11) | true, weakly cited |
| [6] backfill about 70% | yes | yes | supported |
| [7] warehouse export (TRK-144) not live | partly ("staging; not yet live.") | yes (sync line 14) | true, weakly cited |
| [8] budget not confirmed | yes | yes | supported |

All 8 claims are true to their documents; 3 rely on fragment quotes. That is F6 in practice, which is why the human check at G1 stays necessary.

## 5. Predictions compared with the findings
- **Prediction 1 (evaluation):** matched by R6, R13 and R14.
- **Prediction 2 (verifier, F6):** matched by R3. The reviewer found more fragment-quote claims than the one I had judged.
- **Prediction 3 (process):** partly matched by R6 and R19.
- **What I did not predict:** R1, R2, R8 and R11, all holes in the gate and the code. The most serious one, R1, was in exactly the part I trusted most.

## 6. Failed cases
- **live-001 (baseline):** `budget_exhausted`, no answer. Led to Contract 4 (R3–R5).
- **Controlled failure F1:** triggered on purpose and caught by `ticket_status`; see [evidence.md](evidence.md) §5.
- **R1, reproduced:** a tampered proposal reached the register. Now refused (`proposal_tampered`), tested.
- **Near-misses:** 6 of 24 answers at step 7 or 8 of 8.

## 7. Gap Account: what a reviewer of this kind could never reach
The reviewer was a language model in a fresh session, with no tools, reading a bundle I chose.
1. **It cannot run anything.** It found R1 by reading but could not confirm it; I had to reproduce it.
2. **It sees only what I put in the bundle.** It never saw the held-out questions, the git history, the cf-3 approval files (hence R16's false half), or my terminal sessions.
3. **It cannot check what a person did.** Whether I opened the cited documents, ran the tests (R20), or wrote the questions myself rests on my word and my log.
4. **It shares a model family with the system and its builders.** Claude drafted the tests, Claude Code implemented them, a Claude model answers the questions, and a Claude model reviewed it. Shared blind spots are possible; a human or a different model might find what all of them miss.
5. **It cannot see the world behind the corpus.** Whether tickets are the truth (F10), and whether synthetic documents resemble real ones, are outside its reach.
6. **It cannot measure reliability.** One live run per question; run-to-run variance and real-world accuracy are unmeasured.

## 8. Known gaps that remain after the fixes
- **Identity:** approval identity is not authenticated, and approval lines are not signed (R2, JS5 A1).
- **Corpus root:** `apply --corpus` is chosen by whoever runs it (R8).
- **Check-to-append window:** `append_entry` doesn't re-hash sources between `check_apply` and the write.
- **`model_question`:** outside the fingerprint; it only informs the approver.
- **Tampered proposals at approve time:** `approve` still displays one; `apply` refuses it.
- **Quote support (F6):** no code check that a quote supports its claim; only the human at G1.
- **Retraction:** not built (R15).
- **Run-once held-out:** rests on git history, not code (R7).
- **Variance:** not measured (R14).
