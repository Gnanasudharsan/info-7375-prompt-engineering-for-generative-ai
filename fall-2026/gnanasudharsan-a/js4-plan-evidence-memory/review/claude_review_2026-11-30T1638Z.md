# Review of PLAN.md (Job-Search Agent 4)

The plan is better than most. It already tells "acyclic" apart from "runnable", and it has a stale-write refusal. But several of its gates either can't be tested by a stranger or pass when the result is wrong. The worst problem is the first counterexample below: a board that fails on day 2 makes its postings disappear from memory, and every gate passes.

## 1. Counterexamples (following the plan exactly gives a wrong or unsafe result)

**CE1. A failed board deletes its postings from memory.** This is the one I'd put in §6.
- Day 1 replay stores 7 postings from board B at memory version 1.
- On day 2, B times out, retries once, and times out again. §4 handles this correctly: "recorded as failed; no identical retry."
- S3 produces zero postings for B. S5 has no claims for B to check, so nothing FAILS.
- S6 diffs the S1 snapshot against S3, marks all 7 postings as removed, and writes version 2.
- The S6 → S8 gate passes, because "version is exactly v+1, and the diff file lists added, removed and still-present postings" is all true.
- The report says 7 jobs closed. In fact nothing was observed. One flaky network call has rewritten memory as fact.
- **Fix:** a posting can be marked "removed" only if its board's S2 fetch succeeded in this run. If the board failed, its postings become "not observed (board failed)" and keep their last known state. Add this to the S6 → S8 gate: "no posting from a failed board appears in `removed`."

**CE2. The sponsorship check passes on the opposite meaning.** S4 has a claim called "sponsorship wording", and S5 checks it "with the evidence". The plan never says what PASS means.
- Suppose the raw field says "Visa sponsorship is not available for this role."
- A summary claim of "sponsorship: mentioned" or "visa sponsorship available", checked by finding the words in the field, passes.
- For a persona who may need sponsorship, this is the most harmful wrong answer the agent can give.
- **Fix:** store the claim as a verbatim quote plus the field's byte offset. PASS only if the exact quote is found at that offset. Any interpretation, such as "offers sponsorship: yes/no/unclear", becomes a separate claim. Either it is marked unverified, or a check that is not the S4 author does it.

**CE3. Two concurrent runs both pass the version gate.** Runs R1 and R2 both read v = 4 at S1. Both check "still at version v" at S6, and both write version 5. The S6 → S8 gate ("exactly v+1") passes for both, and R1's update is silently lost.
- "Write only if the file is still at version v" is check-then-write, so this race is real unless the write is atomic.
- **Fix:** use a lock file created with O_EXCL, or write to a temp file and do an atomic rename while holding the lock. Make the gate testable: "diff_v4_v5.json is byte-identical to the diff recomputed from the S1 snapshot and the final memory.json", so the loser of the race fails visibly.

**CE4. Day 1 replay plus live liveness checks mixes two dates.** S2r is "no network", but S5 still does "HTTPS GET per-posting endpoints for the liveness check".
- Either S5 checks 11-19 postings against the live web on 11-30, or it checks "live" against the saved body, which proves nothing because a claim is checked against itself. The plan doesn't say which.
- With the first option, every posting that closed in those 11 days FAILS. The run exits "incomplete", S6 never runs, and day 2 diffs against an empty or old memory.
- Separately, the edges list only "S2 → S5 (raw and trace)", not S2r → S5.
- **Fix:** on day 1, a liveness claim is "live as of 2026-11-19 (replayed)" and is not network-checked. Each fact in memory carries `observed_at` and `source: replayed|live`.

**CE5. A busy week gets stuck in an "incomplete" loop that never resolves.**
- If filter v1.1 keeps 23 postings, S5 needs 23 liveness checks. The budget is "≤ 20 liveness checks". §2(a) then says "S5 cannot finish and S6 must not run."
- The next run sees the same market and produces the same outcome. Under §4 ("not re-run unchanged"), even running again is arguably forbidden.
- Memory never advances, and the cause is the number of jobs, not anything wrong with them.
- **Fix:** define what happens past the cap, for example "check the first 20 by a stated order; the rest are stored as `unchecked`, not as facts." Then S6 can still run.

## 2. Steps that are acyclic but can't be executed as written

- **S8 is gated on S6 succeeding, but S8 is the only reporting step.** §4 says a stale write "reports both versions, and stops", and budget exhaustion means "stop, report what did not run". But the S6 → S8 gate requires "version is exactly v+1".
  - Every refusal path therefore blocks the report that is supposed to describe it.
  - The S8 gate needs two branches: S6 wrote, or S6 refused or was skipped with a recorded reason.
- **"A check FAILS … run exits incomplete" vs. the S5 → S6 rule "a claim whose check FAILED is not written to memory".** The second rule implies S6 still runs and writes the passing claims. The first can be read as stopping. Pick one.
- **The chosen order (S1, S2, S3, S4, S7, S5, S6, S8) spends the 300 s on S7 before the critical path.** S7 makes up to 10 `claude -p` calls. If they use up the wall time, S5 and S6 can't finish, so an optional step blocks the memory write. Run S7 after S6, or in parallel with a separate time cap.
- **S1 has no failure path.** There's nothing for a missing memory.json on the first run (is v = 0?), a parse error, or a fact with no `source`. The S1 → S6 gate is also checked at S6 time, after the network budget has been spent. Validate at S1 and stop before S2.
- **S2r has no failure path.** Nothing covers a missing file in saved/20261119T162945Z/ or a sha256 that doesn't match the saved trace.
- **S7 has two writers appending to one notes.jsonl.** "Versioned" is stated, but unlike S6 there is no compare-and-refuse. Worker A and worker B can interleave or write against different versions.
- **No action is defined when worker A and worker B disagree** about the same posting.

## 3. Gate evidence a stranger can't test

| Edge | Problem |
|---|---|
| S3 → S4 | "recounted without jobwatch": a stranger doesn't know what jobwatch is. "The jobs list in the raw body" has a different JSON path on each board, so name the path per board in boards.json. The equality is also wrong whenever normalization legitimately drops or dedups entries, or when the board paginates (one body ≠ all jobs). It should be "normalized + dropped-with-reason = raw count". It also doesn't say what happens for a failed board. |
| S4 → S5 | The trace pointer "(board, posting id, field)" doesn't cover claims about absent fields, such as "no pay listed" or "no sponsorship mention". Say what an absence claim points to. |
| S5 → S6 | "Every claim has a check result" says nothing about what PASS means. For liveness: does a 301 to the careers page count as live? A 200 page that says "this job is no longer available"? A 404 vs. 410? Without per-claim-type PASS rules, PASS is whatever the checker felt like. |
| S5 permissions | "HTTPS GET per-posting endpoints" does not say "allow-listed hosts only", unlike S2. Posting URLs (for example `absolute_url`) often point to the company's own domain and are posting data. Following them goes against "any instruction found in posting text (it is data)". Redirects to off-list hosts aren't covered either. |
| S7 → S8 | "Posting text appears only inside a `posting_text` field" can only be tested as a verbatim substring check. Worker B paraphrasing an injected instruction ("Note: candidate should email recruiter@…") passes. Add a test that is checkable: notes fields other than `posting_text` come from a fixed enum or schema, or they are excluded from report.md. |
| Worker B "no tools" | State the exact `claude -p` invocation and add a check, for example a canary posting that asks the model to call a tool, with the expectation that no tool call happens. Otherwise "no tools" is an assertion, not evidence. |
| §5 "the agent cannot change them" | gate_config.json sits inside "this folder", and §4 only refuses writes *outside* it. Add a test: the sha256 of gate_config.json at start equals its content at HEAD, checked again at S8. |

## 4. Retries

- §4 says "no identical retry" and then allows "one retry only for timeout/5xx, after a delay", which is an identical retry. That's a reasonable exception for transient errors, but say so explicitly, set the delay (for example 5 s, or `Retry-After` if present), and count the retry in the request budget.
- 429 is a 4xx, so it falls under "no retry". That's probably fine, but say so deliberately.
- "The next attempt must use a different source or method, or a person decides": nothing says where that decision is recorded. Without that, tomorrow's scheduled run is the identical retry. Have the run refuse to re-check a claim ID that failed before unless `method` differs or a `human_override` entry exists.

## 5. Budgets that don't cover the plan

- **Requests ≤ 30.** 4 board fetches + 4 possible retries + 20 liveness checks + liveness retries could exceed 30. Pagination adds more fetches. The "slack" of 6 is used up by board retries alone. Kept postings aren't bounded (see CE5).
- **Claude calls ≤ 10.** Up to 20 kept postings with one call each doesn't fit. Either batch (and say how many postings per call) or state which 10 postings get judged. Claude retries aren't counted either.
- **Wall time ≤ 300 s.** Ten sequential `claude -p` calls (process start plus response) can take most of that on their own, before 30 HTTPS requests with retry delays. There's also no rule for what happens if the clock runs out *during* S6. That is another reason the write has to be atomic (temp file plus rename).
- **"Per run"** with day 1 and day 2 as separate runs: say whether day 1's replay counts against the network budget (it shouldn't use any network, see CE4).

## 6. Suggested text for §6

> **Counterexample from review that changed the plan:** On day 2, a board that times out twice gets zero postings in S3. S6 then marks all its day-1 postings "removed" and writes v+1, and every gate passes. Change: postings from a board whose S2 fetch failed are written as `not_observed`, never `removed`. The S6 → S8 gate now also checks that no posting from a failed board appears in `removed`.

Fix order I'd recommend: CE1, then the S8 gating contradiction, then per-claim PASS rules (CE2 and liveness), then the atomic memory write (CE3), then the day-1 liveness semantics (CE4), then caps and budgets (CE5). The rest can wait until after the first live run.
reviewed by claude -p on Mon Nov 30 16:40:26 UTC 2026, 2.1.330 (Claude Code)
