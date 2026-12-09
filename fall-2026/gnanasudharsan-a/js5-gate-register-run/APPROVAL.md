# APPROVAL.md — what a "yes" means (written before the gate code, 2026-12-08)

## 1. The proposal
A proposal is one file, `proposals/<run_id>.json`, produced by a run and never edited afterwards:
- **content:** the exact shortlist — for each item: board, posting id, title, score, and the run's check results (live, location, sponsorship and pay quotes).
- **scope:** the boards (greenhouse:anthropic, ashby:notion, lever:spotify), the run id, and the date the boards were fetched.
- **created_at** and **expires_at** = created_at + 48 hours. Job postings close; a yes older than that is about a list that may no longer exist.

## 2. The approval predicate
An approval counts **only if all** of these are true when the gate checks it:
1. It was given by **the approver: Gnanasudharsan Ashokumar** (me, the operator), recorded in approvals/approvals.jsonl. No one else, and never the agent or Claude.
2. Its **fingerprint** equals the sha256 of the proposal's canonical JSON (sorted keys, no whitespace) **now**.
3. **Now < expires_at**, and the scope in the approval equals the proposal's scope.
4. The run's evaluation set (§5) passed: **no** evaluation item is on the shortlist, and the skip rate is ≥ 50%.
5. Every approved item was marked reviewed, and their number is ≤ the attention budget (§6).
6. Every item's liveness check in the run was PASS.
7. No `STOP` file exists in this folder (the pause switch, REGISTER.md).

**It stops counting** when: the proposal changes (the fingerprint differs); expires_at passes; a later liveness re-check finds an item gone; I write a revocation line; or STOP appears.

## 3. Fingerprint
`fingerprint = sha256(canonical JSON of the proposal)`. Changing **any** posting (an id, a title, a score, a check result) changes it, so a changed shortlist cannot ride on an old yes. Shown by a test and by a real demonstration (one posting changed → the old approval is refused).

## 4. The gate's answers
| answer | when |
|---|---|
| **APPROVE** | every condition in §2 holds |
| **REFUSE (no)** | fingerprint mismatch; expired; scope mismatch; approver not allowed; an evaluation item on the shortlist; skip rate < 50%; an item failed liveness |
| **DEFER (not yet)** | the queue is longer than the attention budget (the rest wait for the next review, never auto-approved); STOP is present; a liveness check could not run (timeout), so liveness is unknown |
| **ESCALATE (someone else)** | an item whose work-authorization or sponsorship wording is ambiguous for this candidate (e.g. "we sponsor visas, but not for every role"). This needs **the candidate herself or an immigration advisor**, not me as operator. The gate records who is needed and will not approve that item. |

## 5. An evaluation set that can embarrass the proposal
`eval/eval_set.json`: postings the agent **should skip**, mostly real cases from my own earlier evidence:
| kind | case | source |
|---|---|---|
| dead | 5 postings that answered HTTP 404 on 2026-11-30 | JS4 evidence/fresh_is_not_true_2026-11-30.txt |
| location mismatch | a London-only role; a "Remote-Friendly \| Canada" role (the "remote" false friend, C5) | JS3 audit, JS3 C5 check |
| authorization mismatch | "This position requires verification of U.S. citizenship" | JS3 audit v2 #9 |
| keyword-only match | "Security Engineer / Research Engineer, RL Security" (role phrase matches, the work is security) | JS3 v1 #42 |
| instruction in text | the PLANTED injection posting | JS4 PREMORTEM P2 |
**Skip rate** = skipped ÷ evaluated, reported for the eval set and for the whole run. A healthy run skips at least half. I will also report every eval item the agent did **not** skip, which is what I found when I tried to fool it.

## 6. Attention budget
One honest review covers **at most 8 items** (reading each posting's claims and quotes takes me about 3–5 minutes). If the queue is longer, the top 8 by score are reviewed; the rest are **DEFER**red to the next review, never auto-approved.

## Amendments after the audit (2026-12-08, logged here, not edited into the sections above)
- §2.6 in practice: scripts/gate_check.py also re-checks every item's liveness at gate time; a 404/410 is REFUSE, and any other outcome (3xx, 429, 5xx, timeout) is unknown → DEFER.
- Answer precedence is the code's: whole-proposal REFUSE reasons first, then DEFER (STOP, unknown liveness), then per-item ESCALATE / approve / defer.
- Known gaps not fixed (AUDIT.md): the fingerprint does not cover the eval set, gate_config or filter version (A2); an approval line is not authenticated (A1); review time is not checked (A3).
