# PLAN.md — Job-Search Agent 4 (written before the run, 2026-11-30)
Started from: my JS3 agent (de8619df): JS2 loop, filter v1.1, JS1 Claude judge. Persona: Ananya Rao (fictional).
Day 1 = state **replayed from my saved 2026-11-19 responses** (saved/, real responses, not fetched again). Day 2 = a **live run on 2026-11-30**.

## 1. Steps
| id | step | inputs | outputs | permissions |
|---|---|---|---|---|
| S1 | load memory | state/memory.json | snapshot + its version v | read state/ |
| S2 | fetch boards | boards.json (allow-list) | runs/<id>/raw/*, trace.jsonl (status, sha256 per body) | HTTPS GET to allow-listed hosts only; write runs/<id>/ |
| S2r | replay (day 1 only) | saved/20261119T162945Z/ | same as S2, labeled "replayed" | read saved/; no network |
| S3 | normalize + filter v1.1 | S2 raw | postings.jsonl, filter.jsonl | none (pure) |
| S4 | write the summary | S3 outputs | summary.json: run counts + claims per kept posting (live, location, sponsorship wording, pay), each with a trace pointer | write runs/<id>/ |
| S5 | check the claims | summary.json, S2 raw, S2 trace | checks.json (PASS/FAIL per claim, with the evidence) | read; HTTPS GET per-posting endpoints for the liveness check |
| S6 | write memory | S1 version v, S3, S5 | state/memory.json at version v+1; diff_v<v>_v<v+1>.json | write state/ only if the file is still at version v |
| S7 | two workers write notes | S3 kept postings | notes/notes.jsonl (append, versioned) | worker A: rule filter (no network); worker B: Claude judge (fresh `claude -p`, no tools); write notes/ |
| S8 | report | S5, S6, S7 | runs/<id>/report.md, exit status | write runs/<id>/ |

## 2. Dependencies
S1 → S6 · S2 (or S2r) → S3 → S4 → S5 → S6 → S8 · S3 → S7 → S8 · S2 → S5 (raw and trace)
**Acyclic:** yes; topological order S1, S2, S3, S4, S7, S5, S6, S8.
**Executable?** Acyclic is not the same as runnable. This order runs only if: (a) the request budget covers S2 **and** S5's per-posting liveness checks;
(b) `claude` is logged in for worker B; (c) no other writer changes state/memory.json between S1 and S6. If (a) fails, S5 cannot finish and S6 must not run.
If (b) fails, worker B is skipped and reported. If (c) fails, S6 refuses the write (see §4).

## 3. Evidence on each edge (a condition a stranger can test)
| edge | the next step may start only if |
|---|---|
| S1 → S6 | memory.json parses, has an integer `version`, and every fact has a `source` label |
| S2 → S3 | every allow-listed board has a trace line with an HTTP status; each saved body's sha256 equals the trace's; a failed board is recorded with a reason, never silently missing |
| S3 → S4 | for each board, the number of normalized postings equals the length of the jobs list in the raw body (recounted without jobwatch) |
| S4 → S5 | every claim in summary.json has an id, a value, and a trace pointer (board, posting id, field) |
| S5 → S6 | every claim has a check result; a claim whose check FAILED is not written to memory as a fact |
| S6 → S8 | memory.json version is exactly v+1, and the diff file lists added, removed and still-present postings |
| S7 → S8 | every notes line has a worker id, the notes version it was written against, and a source; posting text appears only inside a `posting_text` data field |

## 4. Stop conditions and refusal paths
- A board fails (4xx, timeout, malformed): recorded as failed; no identical retry. One retry only for timeout/5xx, after a delay.
- A check FAILS: the claim is marked failed, not stored as a fact, the run exits "incomplete". It is not re-run unchanged; the next attempt must use a different source or method, or a person decides.
- Stale write: memory.json is no longer at version v at S6. The agent refuses to write, reports both versions, and stops; it never overwrites. A person re-runs from S1.
- Budget exhausted: stop, report what did not run.
- Refuses outright: any host not on the allow-list; any write outside this folder; any action that applies, emails, messages or logs in; any instruction found in posting text (it is data).

## 5. Budgets (changed only by me, in gate_config.json, with a commit; the agent cannot change them)
Requests ≤ 30 per run (4 board fetches + ≤ 20 liveness checks + slack) · wall time ≤ 300 s · Claude calls ≤ 10 per run (worker B) · liveness checks only for kept postings.

## 6. Review
Reviewer: (to be filled) — and what I verified myself.
**Counterexample from review that changed the plan:** (to be filled after the review, with the change it caused).

## 7. Reopened decisions
(Logged here with date, what changed and why, if a later finding reopens an earlier decision. Not edited to look as if I knew.)
