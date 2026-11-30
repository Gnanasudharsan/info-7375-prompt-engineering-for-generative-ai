# JS4 run 20261130T172529Z-live

**Exit: error** (code 1) — unexpected TypeError: s5_check.<locals>.record() got multiple values for argument 'result'

Mode: live; every fact labeled source `live`, observed_at `2026-11-30T17:25:29Z`.
_"finished" means every step ran and every check passed, not that the answer is right._
_Posting text (titles, quotes, posting_text) is not printed here; see summary.json / checks.json._

## Steps

| step | status | detail |
|---|---|---|
| S1 | ok | {"budgets": {"max_requests": 40, "max_seconds": 300, "worker_b_seconds": 120, "max_claude_calls": 10, "request_timeout": 30}, "memory_version": 1, "postings_in_memory": 899, "gate_config_sha256": "21c78a4837cd9e7acc20ccf943334a47071023ca3ff47be85e756f2d277dd877", "gate_config_matches_head": true} |
| S2 | ok | {"boards": {"greenhouse:anthropic": "ok", "ashby:notion": "ok", "lever:spotify": "ok", "greenhouse:zz-no-such-board-7375": "failed"}, "requests_used": 4} |
| S3 | ok | {"filter": "1.1 (v1.0 + C1 + C4)", "kept": 16, "dropped": {"greenhouse:anthropic": 0, "ashby:notion": 0, "lever:spotify": 0}} |
| S4 | ok | {"claims": 68, "kept": 16, "planted": true} |
| S5 | not_run |  |
| S6 | not_run |  |
| S7 | not_run |  |
| S8 | ok |  |

## Budgets (gate_config.json, PLAN.md §5)

- requests 5 / 40; seconds S1-S6 5.6 / 300; Claude calls 0 / 10; worker B cap 120 s; budget hit: none

## Boards

| board | status | http | attempts | postings | reason |
|---|---|---|---|---|---|
| greenhouse:anthropic | ok | 200 | 1 | 629 |  |
| ashby:notion | ok | 200 | 1 | 175 |  |
| lever:spotify | ok | 200 | 1 | 101 |  |
| greenhouse:zz-no-such-board-7375 | failed | 404 | 1 | null | not_found |

## Not run

- S5, S6, S7
