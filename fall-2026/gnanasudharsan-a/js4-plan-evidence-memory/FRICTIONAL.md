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
