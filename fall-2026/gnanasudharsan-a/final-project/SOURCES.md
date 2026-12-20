# SOURCES

## What Claude contributed (kept up to date as I go)
| Date | Tool | What | What I did with it |
|---|---|---|---|
| 2026-10-09 | Claude Code | generated the 6 synthetic Northwind documents from my spec (October alternatives test) | reused here as `corpus/` and `tests/fixtures/corpus/` |
| 2026-12-10 | Claude (claude.ai chat) | drafted packet 01–06, the 74 contract tests (`tests/`), `gate_config.json`, this README skeleton | committed unedited at first (`f965184`); on 2026-12-14 I accepted the defaults and added my own answers (Update 1, versions, F1 prediction) |
| 2026-12-14 | Claude Code | implemented `decisiontrace/` against the gate contract and Contracts 2–3 (`29b8ff1`, `f743c7a`, `3fa57d3`) | I approved, changed or rejected each plan (accepted defaults a–g, changed h) and re-ran the checks before committing |
| 2026-12-14 | Claude (chat) | drafted the tests for Contracts 2–3 | committed before implementation |
| 2026-12-14 | Claude Code | generated the 8 corpus v2 documents from my spec (`43dc307`) | I read all 8 |
| 2026-12-16 | Claude (chat) | wrote `questions/write_questions.py`, which only formats the questions I typed | I typed all 24 questions |
| 2026-12-16 | Claude (chat) | drafted the tests for Contracts 4 and 5; recommended freezing at prompt v1 | committed before implementation; the freeze decision was mine |
| 2026-12-16 | Claude Code | implemented Contracts 4 and 5 (`b635004`, `00b4b8f`) | re-ran the checks; read the Contract 5 diff |
| 2026-12-16 | Claude (chat) | drafted evidence.md, artifact.md, the README rewrite, the reviewer instructions, the audit note (verdicts and Gap Account), STRANGER-RUN.md and this reflection; checked the audit findings against the code and reproduced R1 | I read them; the verdicts, decision and sign-off are mine |
| 2026-12-14 to 16 | `claude -p` (claude-opus-5-5) | answered the questions in live-001, dev-01 and heldout-01; reviewed the bundle (`evidence/audit/`) | outputs saved unedited, with their dates |
| 2026-12-20 | Claude (chat) | drafted the demo narration script; edited the demo video (cut, zoom, held frames, two title cards, loudness leveling); drafted the README Demo and "Changed since October" sections, the brief.md link fix, the link-check script and today's FRICTIONAL entries | I recorded the footage and my own narration, checked the script against FRICTIONAL, watched the full video and checked both cards, and read every line before committing |

## What I wrote
- My gate decisions (2026-12-14): accepted the proposed approver, expiry, review minimum and 12/12 question split; Update 1 status.
- The F1 prediction in `packet/pre-mortem.md`, in my own words.
- The system prompt `prompts/system.md` (v1, the only version used).
- My three audit predictions (`packet/audit-note.md` §1).
- The 24 questions (Dec 16), every approval, and the audit verdicts in packet/audit-note.md.
- The demo footage and narration, in my own voice (2026-12-20).

## Reused from my own earlier work
- Ideas from JS5 (`../js5-gate-register-run/`): the fingerprint-bound approval, the STOP file, the controlled-failure write-up, the claim graph and link checker (not ported; links were checked with a short script instead). The JS5 AUDIT findings A1, A2 and A6 shaped [action-surface-map.md](packet/action-surface-map.md).

## Third-party
- pytest 8.4.2 (MIT).
