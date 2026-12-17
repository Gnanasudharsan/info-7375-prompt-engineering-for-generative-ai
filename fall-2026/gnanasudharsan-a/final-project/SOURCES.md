# SOURCES

## What Claude contributed (kept up to date as I go)
| Date | Tool | What | What I did with it |
|---|---|---|---|
| 2026-10-09 | Claude Code | generated the 6 synthetic Northwind documents from my spec (October alternatives test) | reused here as `corpus/` and `tests/fixtures/corpus/` |
| 2026-12-10 | Claude (claude.ai chat) | drafted packet 01–06, the 74 contract tests (`tests/`), `gate_config.json`, this README skeleton | committed unedited at first (`f965184`); on 2026-12-14 I accepted the defaults and added my own answers (Update 1, versions, F1 prediction) |

## What I wrote
- My gate decisions (2026-12-14): accepted the proposed approver, expiry, review minimum and 12/12 question split; Update 1 status.
- The F1 prediction in `packet/pre-mortem.md`, in my own words.
- The 24 questions (Dec 16), every approval, and the audit verdicts in packet/audit-note.md.

## Reused from my own earlier work
- Ideas from JS5 (`../js5-gate-register-run/`): the fingerprint-bound approval, the STOP file, the controlled-failure write-up, the claim graph and link checker (to be ported). The JS5 AUDIT findings A1, A2 and A6 shaped [action-surface-map.md](packet/action-surface-map.md).

## Third-party
- pytest 8.4.2 (MIT).
