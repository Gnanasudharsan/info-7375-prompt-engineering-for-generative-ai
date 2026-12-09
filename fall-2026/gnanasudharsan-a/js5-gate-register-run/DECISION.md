# DECISION.md — would I rely on this agent for my own search tomorrow?

## Decision
**NARROW.** I would use it **only as a watcher**: which postings are new, which are gone, which are still live, each with its source and date. I would **not** use its shortlist as a list to act on, and I would not let it judge fit or sponsorship for me.

## Why (each reason is a record)
| reason | record |
|---|---|
| The gate never reached APPROVE: all 17 items escalated on Anthropic's boilerplate sponsorship sentence, and only the candidate or an immigration advisor could clear that | gates/20261209T034220Z-live_20261209T034335Z.json; AUDIT.md A5, B8 |
| The filter still lets through a keyword-only match (RL Security) and passes a "remote" Canada role on location | EVAL_REPORT.md findings 1–2 |
| My own approvals were not reviews (about 1 minute and 16 seconds for 8 items), and the gate cannot tell | FRICTIONAL.md; AUDIT.md A3 |
| The mechanical checks did catch real errors: a planted count (JS4), a swapped posting (fingerprint and liveness), a "dead" posting that came back | CLAIM_GRAPH.md C6, C7, C11; ../js4-plan-evidence-memory/EVIDENCE_MATRIX.md |
| Memory kept every fact labeled with where and when it was seen, and refused a stale write | ../js4-plan-evidence-memory/MEMORY.md |

## What "narrow" means in practice
- **Allowed:** run the watcher, read the diff (added / removed / still present), and the liveness and recount checks, with their dates.
- **Not allowed:** treating the proposal as "jobs to apply to"; any automated verdict on level, fit or sponsorship (worker B included) as a decision.
- **What would change it to ship:** the fingerprint also covers the eval set, gate_config and the filter version (AUDIT A2); approvals that cannot be written by the agent (A1); an eval set with postings it **should keep** (C1); a fix for the "remote" false friend (C7); and a real way to record an escalation answer from a real candidate (A5).

## Transfer reflection
- **A task I will hand to an agent more readily:** watching job boards and diffing what changed. It is mechanical, its every claim can be checked against the source by a different request, and when it is wrong the check shows it (planted count, swapped posting, a 404 that came back).
- **A task I will keep practicing myself:** judging whether a job really fits — its level, its actual work, and what its sponsorship sentence means for one person. Every check I built could confirm that a quote exists; none could tell me what it means for a candidate. And my own 16-second "reviews" showed that this judgment is easy to skip, which is exactly why I need to practice it rather than hand it off.
