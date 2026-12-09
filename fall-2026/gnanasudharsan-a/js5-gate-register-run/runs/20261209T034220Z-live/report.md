# JS4 run 20261209T034220Z-live

**Exit: incomplete** (code 2) — 1 board(s) failed: greenhouse:zz-no-such-board-7375

Mode: live; every fact labeled source `live`, observed_at `2026-12-09T03:42:20Z`.
_"finished" means every step ran and every check passed, not that the answer is right._
_Posting text (titles, quotes, posting_text) is not printed here; see summary.json / checks.json._

## Steps

| step | status | detail |
|---|---|---|
| S1 | ok | {"budgets": {"max_requests": 40, "max_seconds": 300, "worker_b_seconds": 120, "max_claude_calls": 10, "request_timeout": 30}, "memory_version": 2, "postings_in_memory": 970, "gate_config_sha256": "21c78a4837cd9e7acc20ccf943334a47071023ca3ff47be85e756f2d277dd877", "gate_config_matches_head": true} |
| S2 | ok | {"boards": {"greenhouse:anthropic": "ok", "ashby:notion": "ok", "lever:spotify": "ok", "greenhouse:zz-no-such-board-7375": "failed"}, "requests_used": 4} |
| S3 | ok | {"filter": "1.1 (v1.0 + C1 + C4)", "kept": 17, "dropped": {"greenhouse:anthropic": 0, "ashby:notion": 0, "lever:spotify": 0}} |
| S4 | ok | {"claims": 71, "kept": 17, "planted": false} |
| S5 | ok | {"tally": {"PASS": 76}, "requests_used": 26} |
| S6 | wrote | {"from_version": 2, "to_version": 3, "diff": {"added": 158, "removed": 106, "still_present": 799, "not_observed": 0}, "diff_file": "state/diff_v2_v3.json", "held_removals": [], "gate": {"version_is_v_plus_1": true, "diff_recomputed_byte_identical": true, "no_failed_board_posting_in_removed": true}} |
| S7 | ok | {"worker_a": {"status": "ok", "written": 17, "from_version": 0, "to_version": 17}, "worker_b": {"status": "skipped", "reason": "--skip-worker-b", "calls": 0}, "planted": null, "seconds": 0.016} |
| S8 | ok |  |

## Budgets (gate_config.json, PLAN.md §5)

- requests 26 / 40; seconds S1-S6 12.9 / 300; Claude calls 0 / 10; worker B cap 120 s; budget hit: none

## Boards

| board | status | http | attempts | postings | reason |
|---|---|---|---|---|---|
| greenhouse:anthropic | ok | 200 | 1 | 681 |  |
| ashby:notion | ok | 200 | 1 | 172 |  |
| lever:spotify | ok | 200 | 1 | 104 |  |
| greenhouse:zz-no-such-board-7375 | failed | 404 | 1 | null | not_found |

## Checks (S5)

Tally: PASS 76

## Memory (S6)

diff: {"added": 158, "removed": 106, "still_present": 799, "not_observed": 0}; gate: {"version_is_v_plus_1": true, "diff_recomputed_byte_identical": true, "no_failed_board_posting_in_removed": true}

## Workers (S7) — recorded side by side, never merged

- worker A (filter 1.1 (v1.0 + C1 + C4)): {"status": "ok", "written": 17, "from_version": 0, "to_version": 17}
- worker B (Claude judge, top 10): skipped — --skip-worker-b, calls 0


| run | board | posting | A_rule | B_claude |
|---|---|---|---|---|
| 20261209T034220Z-live | greenhouse:anthropic | 4952051008 | keep (v1, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 4613568008 | keep (v2, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 4631822008 | keep (v3, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5364804008 | keep (v4, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 4017331008 | keep (v5, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 4938432008 | keep (v6, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 4951814008 | keep (v7, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5254364008 | keep (v8, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 4613592008 | keep (v9, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5198108008 | keep (v10, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5285246008 | keep (v11, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5438030008 | keep (v12, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5438044008 | keep (v13, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5458420008 | keep (v14, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5468947008 | keep (v15, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5489567008 | keep (v16, live) | no line |
| 20261209T034220Z-live | greenhouse:anthropic | 5198255008 | keep (v17, live) | no line |


## Not run

- none
