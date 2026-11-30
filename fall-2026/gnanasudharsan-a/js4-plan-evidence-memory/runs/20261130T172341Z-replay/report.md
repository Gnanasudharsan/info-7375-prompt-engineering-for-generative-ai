# JS4 run 20261130T172341Z-replay

**Exit: incomplete** (code 2) — 1 board(s) failed: greenhouse:zz-no-such-board-7375

Mode: replay; every fact labeled source `replayed`, observed_at `2026-11-19T16:29:45Z`.
_"finished" means every step ran and every check passed, not that the answer is right._
_Posting text (titles, quotes, posting_text) is not printed here; see summary.json / checks.json._

## Steps

| step | status | detail |
|---|---|---|
| S1 | ok | {"budgets": {"max_requests": 40, "max_seconds": 300, "worker_b_seconds": 120, "max_claude_calls": 10, "request_timeout": 30}, "memory_version": 0, "postings_in_memory": 0, "gate_config_sha256": "21c78a4837cd9e7acc20ccf943334a47071023ca3ff47be85e756f2d277dd877", "gate_config_matches_head": true} |
| S2 | replaced_by_S2r |  |
| S3 | ok | {"filter": "1.1 (v1.0 + C1 + C4)", "kept": 15, "dropped": {"greenhouse:anthropic": 0, "ashby:notion": 0, "lever:spotify": 0}} |
| S4 | ok | {"claims": 63, "kept": 15, "planted": false} |
| S5 | ok | {"tally": {"PASS": 48, "not_network_checked": 15}, "requests_used": 0} |
| S6 | wrote | {"from_version": 0, "to_version": 1, "diff": {"added": 899, "removed": 0, "still_present": 0, "not_observed": 0}, "diff_file": "state/diff_v0_v1.json", "held_removals": [], "gate": {"version_is_v_plus_1": true, "diff_recomputed_byte_identical": true, "no_failed_board_posting_in_removed": true}} |
| S7 | ok | {"worker_a": {"status": "ok", "written": 15, "from_version": 0, "to_version": 15}, "worker_b": {"status": "skipped", "reason": "--skip-worker-b", "calls": 0}, "planted": null, "seconds": 0.015} |
| S8 | ok |  |
| S2r | ok | {"boards": {"greenhouse:anthropic": "ok", "ashby:notion": "ok", "lever:spotify": "ok", "greenhouse:zz-no-such-board-7375": "failed"}} |

## Budgets (gate_config.json, PLAN.md §5)

- requests 0 / 40; seconds S1-S6 3.3 / 300; Claude calls 0 / 10; worker B cap 120 s; budget hit: none

## Boards

| board | status | http | attempts | postings | reason |
|---|---|---|---|---|---|
| greenhouse:anthropic | ok | 200 | 1 | 638 |  |
| ashby:notion | ok | 200 | 1 | 169 |  |
| lever:spotify | ok | 200 | 1 | 92 |  |
| greenhouse:zz-no-such-board-7375 | failed | 404 | 1 | null | not_found |

## Checks (S5)

Tally: PASS 48, not_network_checked 15

## Memory (S6)

diff: {"added": 899, "removed": 0, "still_present": 0, "not_observed": 0}; gate: {"version_is_v_plus_1": true, "diff_recomputed_byte_identical": true, "no_failed_board_posting_in_removed": true}

## Workers (S7) — recorded side by side, never merged

- worker A (filter 1.1 (v1.0 + C1 + C4)): {"status": "ok", "written": 15, "from_version": 0, "to_version": 15}
- worker B (Claude judge, top 10): skipped — --skip-worker-b, calls 0


| run | board | posting | A_rule | B_claude |
|---|---|---|---|---|
| 20261130T172341Z-replay | greenhouse:anthropic | 4952051008 | keep (v1, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 4613568008 | keep (v2, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 4631822008 | keep (v3, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 5364804008 | keep (v4, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 4017331008 | keep (v5, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 4938432008 | keep (v6, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 4951814008 | keep (v7, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 5254364008 | keep (v8, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 4613592008 | keep (v9, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 5198108008 | keep (v10, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 5438030008 | keep (v11, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 5438044008 | keep (v12, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 5458420008 | keep (v13, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 5468947008 | keep (v14, replayed) | no line |
| 20261130T172341Z-replay | greenhouse:anthropic | 5198255008 | keep (v15, replayed) | no line |


## Not run

- none
