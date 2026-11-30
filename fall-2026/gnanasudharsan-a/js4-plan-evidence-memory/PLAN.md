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
| S5 | check the claims | summary.json, S2/S2r raw, trace | checks.json (PASS/FAIL per claim, with the evidence) | read; HTTPS GET to the same 3 allow-listed API hosts only (never a URL taken from posting text; redirects never followed); none on day 1 |
| S6 | write memory | S1 version v, S3, S5 | state/memory.json at version v+1; diff_v<v>_v<v+1>.json | write state/ only if the file is still at version v |
| S7 | two workers write notes (after S6, own time cap 120 s) | S3 kept postings | notes/notes.jsonl (versioned, same lock as memory) | worker A: rule filter (no network); worker B: Claude judge on the top 10 kept by score (fresh `claude -p` in an empty temp dir, no tools); write notes/ |
| S8 | report | S5, S6, S7 | runs/<id>/report.md, exit status | write runs/<id>/ |

## 2. Dependencies
S1 → S6 · S2 (or S2r) → S3 → S4 → S5 → S6 → S7 → S8 · S2/S2r → S5 (raw and trace) · S6 → S8 · S7 → S8
**Acyclic:** yes; order S1, S2/S2r, S3, S4, S5, S6, S7, S8 (S7 moved after S6 by the review, so an optional step cannot use up the time the memory write needs).
**Executable?** Acyclic is not the same as runnable. This order runs only if: (a) the request budget covers S2 **and** S5's per-posting liveness checks;
(b) `claude` is logged in for worker B; (c) no other writer changes state/memory.json between S1 and S6. If (a) fails, S5 cannot finish and S6 must not run.
If (b) fails, worker B is skipped and reported. If (c) fails, S6 refuses the write (see §4).

## 3. Evidence on each edge (a condition a stranger can test)
| edge | the next step may start only if |
|---|---|
| S1 → S2 | checked at S1, before any network: memory.json missing → version 0, empty (first run); present → parses, integer `version`, every fact has `source` (replayed\|live) and `observed_at`; otherwise stop. gate_config.json sha256 equals its content at HEAD |
| S2r → S3 | every saved file exists and its sha256 equals saved/20261119T162945Z/SHA256SUMS; otherwise stop |
| S2 → S3 | every allow-listed board has a trace line with an HTTP status; each saved body's sha256 equals the trace's; a failed board is recorded with a reason, never silently missing |
| S3 → S4 | for each successful board: normalized + dropped-with-reason = the raw count, recounted by scripts/check_run.py (which does not import the agent's code) from the per-board path (greenhouse/lever: `jobs` or the list; ashby: `jobs`) |
| S4 → S5 | every claim has an id, a type, a value and a trace pointer (board, posting id, field); a claim about an absent field (e.g. "no pay stated") points to the field and states `absent` |
| S5 → S6 | every claim has a result under its type's PASS rule (§3a); FAILED or `unchecked` claims are not written as facts |
| S6 → S7/S8 | either (wrote) memory.json is at v+1, the diff lists added / removed / still-present / not_observed, **no posting from a failed board is in `removed`**, and the diff recomputed from the S1 snapshot and the new file is byte-identical; or (refused/skipped) a reason is recorded and memory.json is unchanged |
| S7 → S8 | every notes line has worker id, notes version, source; all fields except `posting_text` come from a fixed schema (enums, ids, numbers); report.md never prints `posting_text`; A and B are recorded side by side, never merged |

### 3a. PASS rule per claim type
- **live**: day 2: the per-posting API on the same host returns 200 for that id (404/410 = gone; 3xx/other = FAIL, not live). Day 1: "live as of 2026-11-19 (replayed)", not network-checked.
- **new / removed**: computed from memory vs. this run, only for boards whose fetch succeeded; postings of a failed board are `not_observed`.
- **location, sponsorship wording, pay**: the claim is a verbatim quote plus its field; PASS only if that exact text is found in that field of the raw body. Any interpretation (e.g. "sponsors: yes") is a separate claim, marked unverified.
- **counts in the summary**: equal to the recount from raw bodies by check_run.py.

## 4. Stop conditions and refusal paths
- A board fails (4xx incl. 429, timeout, malformed): recorded as failed; its postings become `not_observed`, never `removed`. The one allowed exception to "no identical retry": a single retry for timeout/5xx after 5 s, counted in the budget.
- A check FAILS: the claim is not stored as a fact; S6 still writes the passing facts; the run exits `incomplete`. A later run does not re-check that claim id with the same method unless a `human_override` line in notes/ says so.
- More than 20 kept postings: the top 20 by score are checked; the rest are stored `unchecked`, not as facts.
- Stale write: S6 takes a lock file (created with O_EXCL), re-reads the version, and writes via temp file + atomic rename only if it is still v. Otherwise it refuses, reports both versions, leaves memory.json unchanged, and S8 still reports. A person re-runs from S1.
- S1 invalid (parse error, unlabeled fact) or gate_config changed: stop before S2, report.
- Budget exhausted: stop, report what did not run.
- Refuses outright: any host not on the allow-list; any write outside this folder; any action that applies, emails, messages or logs in; any instruction found in posting text (it is data).

## 5. Budgets (changed only by me, in gate_config.json, with a commit; the agent cannot change them)
Requests ≤ 40 per run (4 board fetches + up to 4 retries + ≤ 20 liveness checks + retries) · wall time ≤ 300 s for S1–S6, plus 120 s for S7 · Claude calls ≤ 10 (worker B, top 10 kept by score, one call each, no retries) · day 1 (replay) uses no network budget.

## 6. Review
Reviewer: **Claude, as a first reviewer** (`claude -p`, fresh session in /tmp, no repo access), 2026-11-30: review/claude_review_*.md. The draft it reviewed is the commit before this one.
What I verified myself: each criticism against the plan's text; and with evidence (evidence/plan_review_checks_2026-11-30.txt):
- Pagination: **rejected for Greenhouse** — the saved response has meta.total = 638 = jobs in the body. Not verified for Ashby/Lever (no total field).
- Redirects: the plan text was silent, but jobwatch/transport.py never follows redirects (cross-host → PolicyViolation). Accepted as a wording fix.
- Allow-list: policy.py allows exactly 3 hosts, GET only; S5 is now limited to them.
Accepted: CE1–CE5, the S8 gating contradiction, partial write vs. incomplete, S7 after S6, S1/S2r failure paths, the notes race, A/B disagreement, retry wording, budgets, gate_config check.

**Counterexample from review that changed the plan (CE1):** on day 2 a board times out twice; S3 has zero postings for it; S6 would mark all its day-1 postings
"removed" and write v+1, and every gate would pass — one flaky call rewriting memory as fact. **Change:** postings of a board whose fetch failed are written as
`not_observed`, never `removed`, and the S6 gate checks that no failed-board posting is in `removed`.

## 7. Reopened decisions
(Logged here with date, what changed and why, if a later finding reopens an earlier decision. Not edited to look as if I knew.)
- 2026-11-30 (during the build): gate_config.json still held JS2's budgets (max_requests 10) while §5 says 40; Claude Code had hard-coded §5's values in the runner.
  §5 says budgets change only in gate_config.json by me, so I updated gate_config.json to §5's values and had the runner read them. Nothing ran before this.
- 2026-11-30 (same build): JS2's tests/test_loop.py::test_L19 required gate_config.json to equal JS2's budgets as a whole, so any added key failed it.
  I narrowed it: every JS2 budget must still be exactly GATE §3's, and the only extra key allowed is "js4". JS2's budgets and loop are unchanged.
