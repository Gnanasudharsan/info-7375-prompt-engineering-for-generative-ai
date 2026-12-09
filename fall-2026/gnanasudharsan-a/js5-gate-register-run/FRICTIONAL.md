# FRICTIONAL — Job-Search Agent 5

## 2026-12-08 — Starting point
Copied from my JS4 final commit f092ef41 (js4-plan-evidence-memory): jobwatch/, tests/, persona/, prompts/, scripts/, boards.json, gate_config.json,
FILTER.md (filter v1.1), and state/memory.json (JS4 memory v2, carried over and labeled as such; its facts keep their JS4 source labels).
Not copied: JS4 runs, notes, evidence (linked from the packet instead). The JS4 folder is unchanged (submitted).

## 2026-12-08 — Gate build (Claude Code, default mode) and what its dry run found
- 228 then 229 tests pass. Claude Code ran eval/build_eval_set.py (offline) and called the gate in memory on my JS4 live run; no network, no commits.
- Finding 1: every saved Anthropic posting carries "we aren't able to successfully sponsor visas for every role and every candidate", my APPROVAL.md §4 example of ambiguous wording, so all 16 kept items ESCALATE. I keep the pattern: weakening it to get approvals would be the wrong fix.
- Finding 2: filter v1.1 still keeps "RL Security" (the JS3 keyword false friend), so the evaluation set puts one item on the shortlist and the gate will REFUSE.
- My STOP-switch test (tests/test_js5_stop_switch.py) left refused-run folders in runs/; Claude Code flagged it. The test now removes only the folders it created; the two leftovers were deleted (refused at S1, no network, no data).
- Writes by the new scripts were outside jobwatch/policy.py's allow-list; routed through check_path, with proposals/, approvals/, gates/, eval/ added.
- scripts/validate_course.py (the course repo's handoff check, per AGENTS.md) ran clean: 13 tests OK.

## 2026-12-08 22:43 ET — My first approval was faster than my own attention budget allows
approve.py: I marked all 8 shown items "reviewed" about a minute after the proposal was written; APPROVAL.md §6 assumes 3–5 minutes per item.
The gate does not check review time, so it counted. Nothing was approved (all 17 escalated; REFUSE for the eval item), but this approval is not an honest
review record. The approval in the controlled-failure recovery is done slowly, item by item. Unresolved: the gate cannot tell a fast "y" from a real review.
Second approval (the recovery): 22:45:25–22:45:41, 16 seconds for 8 items. I first wrote in CONTROLLED_FAILURE.md that I "re-reviewed the items slowly";
the timestamps say otherwise, so I corrected it. Both approvals are revoked (a revocation line in approvals/approvals.jsonl); the gate now refuses with
`revoked`. Learned: the gate can count a "y", but it cannot tell whether I read anything. The 8 items share the same sponsorship and boilerplate text, which
made skimming easy, and that is exactly the risk.

## 2026-12-08 — A later finding reopened a JS4 conclusion
JS4 reported 5 postings "confirmed gone" (HTTP 404, 2026-11-30). On 2026-12-09 the eval's liveness check got HTTP 200 for one of them, 5257689008.
JS4 is submitted and unchanged; I record the correction here and in EVAL_REPORT.md. My eval set built its "dead" label from that JS4 evidence, so one eval item
is mislabeled; it was still skipped, but by the filter (A4), not as dead. Learned: "gone" is as perishable as "live"; a remembered 404 needs a date.

## 2026-12-08 — What I accepted, modified, or rejected from Claude
- Accepted: Claude Code's finding that every Anthropic item escalates. I kept the rule rather than weakening it to get an APPROVE.
- Modified: my STOP test after Claude Code showed it left run folders; the writes Claude Code placed outside policy.py's allow-list; C8, C10, C11 claim wording after the audit.
- Rejected: two audit findings as false-positives, with repo evidence the reviewer could not see (B2: commit order; E8: repository search); A8 and A10 judged only partly genuine.
- Corrected in myself: my own sentence "I re-reviewed the items slowly" contradicted the 16-second timestamps; I fixed it and revoked both approvals.

## Unresolved
- The gate cannot reach APPROVE for this candidate (A5), cannot tell a review from a "y" (A3), and does not fingerprint the eval set, config or filter (A2). Approvals are not authenticated (A1).
- The eval set has no should-keep items (C1) and overlaps the filter's design data (C2). Two false friends remain open (RL Security; "remote").
- One JS4 "gone" posting is live again: a single 404 is not a fact.
