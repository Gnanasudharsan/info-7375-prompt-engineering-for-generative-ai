# FRICTIONAL — Job-Search Agent 4

## 2026-11-30 — Starting point
Copied from my JS3 final commit de8619df (js3-filter-tool-score): jobwatch/, tests/, persona/, prompts/, mcp/, scripts/check_run.py and run_filter.py,
boards.json, gate_config.json, FILTER.md (filter v1.1). Not copied: JS3 runs, labels, codex_unrequested/. The JS3 folder is unchanged (submitted).
Lesson carried over from JS3: I check `git status` after every agent session and never `git add` a whole folder blindly.
Baseline after the copy: 198 passed, 3 failed — the MCP server tests, which need JS3 data I did not copy. JS4 does not use the MCP server, so I removed
mcp/ and tests/test_mcp_server.py here; the JS3 server stays in JS3. (Claude chat first gave me 2026-11-24 as today's date; my machine shows 2026-11-30.)

## 2026-11-30 — First plan review failed: Claude Code sign-in had expired
`claude -p` refused: "this login reached its time limit and cannot be renewed" (it had warned on 2026-11-19 that it would end 2026-11-23..26).
This is PLAN.md §2 executability condition (b) failing for real, before any run. Kept as review/attempt_failed_auth_*.txt. Signed in again and re-ran the review.

## 2026-11-30 — Budgets: three tries to put JS4's budgets in gate_config.json
1) Claude Code hard-coded PLAN §5's budgets (gate_config still had JS2's 10 requests). 2) I raised the top-level values, which broke JS2's test_L19 and would
have changed the JS2 loop's budgets. 3) JS2 values back at the top level, JS4's under "js4", the runner reads only that block, and test_L19 narrowed to
"JS2 budgets exactly as GATE §3 + only the js4 key extra". Logged as reopened decisions in PLAN.md §7.

## 2026-11-30 17:25 UTC — First live run crashed in S5 (runner bug); memory untouched
runs/20261130T172529Z-live: S1-S4 ok (5 requests: 4 boards + 1 liveness), then S5 raised TypeError ("record() got multiple values for argument 'result'"),
exit 1. S6/S7 did not run; state/memory.json stayed at version 1 (sha256 ae5dc211... unchanged). The day-1 replay never reached this code path
(no network liveness), so the tests and the replay did not catch it. Kept as evidence; fixed with a regression test, then re-ran live.

## 2026-11-30 — What I accepted, modified, or rejected from Claude
- Accepted from the plan review: CE1–CE5 and the gating, retry and budget fixes. Rejected: the pagination concern for Greenhouse (meta.total = 638 = jobs in the body). Not verified for Ashby/Lever.
- Modified: Claude Code hard-coded budgets; I moved them into gate_config.json ("js4") and narrowed JS2's test_L19 so JS2's budgets stay exact.
- Accepted from Claude Code: the honest note that the quote check shares its text with the generator (it is now a stated limit in EVIDENCE_MATRIX.md).
- Rejected: changing tests to make them pass; every test change is logged (test_L19 narrowed, the MCP tests removed with JS3 data).

## Unresolved
- Worker B judged 8 real postings, not 10 (its time cap); the independence of A and B is partial (same text, same persona author).
- Liveness and removal checks are Greenhouse-only; 60 of 65 removals rest on absence alone.
- The quote check cannot catch a misreading; no check covers the meaning of a sponsorship sentence.
- recount.py was written in the same Claude Code session as the generator: independent code path, not independent authorship.
