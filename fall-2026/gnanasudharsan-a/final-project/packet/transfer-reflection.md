# Transfer reflection

> The decision, the delegate and practice lists, and the sign-off choice are mine (given 2026-12-16). Claude chat drafted the wording and traced the reasons to the records; I read it before submitting.

## 1. Decision: **Narrow**
**Narrow to:** one user, a synthetic (or explicitly consented) corpus in which tickets are the source of truth for work status, and a register treated as a record that a person checks and approves. Not for real company data, not for several approvers, and not for settling disputes about who said what ([brief.md](brief.md)).

**Why it holds up within that scope:**
- Held-out 12/12, run once at `freeze-v1` against a sealed set ([evidence.md](evidence.md) §3).
- The controlled failure was caught by an independent check (§5).
- A real approval reached the register; duplicate, stale-source and (since Contract 5) tampered proposals are refused.

**Why not ship:**
- The approver's identity is not authenticated (audit R2).
- No code checks whether a quote supports its claim: 3 of the 8 claims in my one real register entry are weakly cited ([audit-note.md](audit-note.md) §4).
- Variance is unmeasured, and 6 of 24 answers came at step 7 or 8 of 8 (R14).
- `apply --corpus` is chosen by whoever runs it (R8), and retraction is not built (R15).
- The independent check assumes tickets are true (F10).

**Why not defer:** after the R1 fix, none of the remaining gaps lets anything reach the register without a person approving what they saw. Within the narrow scope the gaps are documented, not hidden.

**Why not stop:** the need is real. In my October test, two tools overstated the migration's status or tied it to the wrong date, and this system catches both (dev d06, d07; controlled failure F1).

**What would move it to ship:** authenticated approvals, a measured F6 rate or a quote-support check, repeated runs for variance, retraction entries, and a run by a real stranger on a clean machine.

## 2. What I will hand to an agent more readily
- **Implementing code against tests**, but only tests I have read line by line. My contract tests were drafted by Claude chat, and no record shows I read them line by line (R9). The audit's worst finding, R1, got through that gap.
- **Generating synthetic data from my spec.** Corpus v2 matched its spec; I still read every file.
- **Drafting documents from my repo's facts**, with every row checked against its file. A draft can be incomplete: evidence.md first described the tampered file as only "work_status changed" (R4).
- **Running a read-only review of my work.** It found R1, which my 157 tests missed. But it cannot run code, check what I did, or see what I did not give it ([audit-note.md](audit-note.md) §7).

## 3. What I will keep practicing myself
- **Reading tests line by line before accepting code.** I did not, and R1 got through.
- **Writing predictions before every run.** I missed two (live-001, dev-01), and both are recorded as missed.
- **Running commands one at a time and reading the output.** Pasting whole blocks caused the unedited first commit (`f965184`), two empty held-out seals (`b924f62`, `0b3cdba`), and two contradictory `sed` lines run together.
- **Reviewing each claim against its source at the gate.** My written review of the approved entry covered only claim [3]; the audit found three weakly cited claims.

## 4. The three devices

### The gate: contract and tests before Claude implemented
| Contract (tests first) | Implementation (Claude Code) |
|---|---|
| Gate `f965184` / `420b7aa` (my decisions, F1 prediction) | `29b8ff1` |
| Contract 2 `c53649a` | `f743c7a` |
| Contract 3 `d53df98` | `3fa57d3` |
| Contract 4 `0d2799f` (after the held-out seal `ccf966c`) | `b635004` |
| Contract 5 `afe5170` (after the audit) | `00b4b8f` |

### The driver's seat
| Who | What they did |
|---|---|
| **Claude chat** | Drafted packet docs 1–6, the tests for all five contracts, evidence.md, artifact.md, the README, the audit-note draft, the reviewer instructions, and `write_questions.py` (it only formats my typed questions). It checked the audit findings against the code and reproduced R1. |
| **Claude Code** | Implemented `decisiontrace/` against each contract; generated the 8 new corpus documents from my spec. |
| **`claude -p` (claude-opus-5-5)** | Answered the questions in the live runs; reviewed the bundle in the audit. |
| **Me** | Chose the project and its scope (the October pitch); approved, changed or rejected each Claude Code plan (accepted a–g, changed h); wrote the system prompt, the F1 prediction and all 24 questions; sealed the held-out set; decided to freeze at prompt v1; made every approval at G1; judged the audit findings and the approved claims; decided Narrow; signed below. |

**Why my part stays mine:**
- **The approval at the gate.** The code binds my yes to what I saw, but it cannot judge whether a quote supports a claim (F6).
- **The questions.** Otherwise the evaluation would only confirm what Claude wrote (F11).
- **Tuning and freeze decisions.** The held-out result is only worth something if those stay mine.
- **Every claim in the packet.** I am the one who has to explain any line of it.

### Sign-off
**Checked, and how:**
- 166 tests pass: I ran them on a clean clone ([self-test transcript](../evidence/selftest/transcript-2026-12-16.txt), commit `986dafe`).
- The README's commands work from a clean clone, and on a second Mac with a different Python: my transcript, and Rithika Sankar Rajeswari's run on 2026-12-20 ([STRANGER-RUN.md](../STRANGER-RUN.md)).
- Held-out ran once, at `freeze-v1`, against a matching seal: `evals/heldout-01/summary.json`, `questions/HELDOUT.sha256`, `git log`.
- The controlled failure was caught by an independent check: `evidence/controlled_failure/` files 1–3.
- The approved register entry: I opened the 3 cited documents and judged all 8 claims ([audit-note.md](audit-note.md) §4).
- The R1 fix: the reproduced failure is now refused (Contract 5 tests).

**Not checked:**
- A line-by-line review of the contract tests: no record shows one (R9).
- That I ran pytest myself before the dev eval: no transcript (R20).
- Run-to-run variance: one live run per question.
- A stranger following the README on their own. Rithika ran a script built from the README's commands on her Mac ([STRANGER-RUN.md](../STRANGER-RUN.md)), which shows the commands run on another machine, not that the README explains itself.
- A live run on another machine or another Claude login.
- Whether each quote supports its claim for the 143 eval claims. I judged only the 8 in the register entry.

**Not claiming:**
- General accuracy or reliability.
- Anything about real company data.
- That the approver is authenticated.
- That the register is tamper-proof.
- That the held-out questions were unseen by the AI assistant helping me.

**Decision: signed, limited to the Checked list above.** Gnanasudharsan Ashokumar, 2026-12-16.
