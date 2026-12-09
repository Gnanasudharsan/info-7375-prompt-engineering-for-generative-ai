# AUDIT.md — audit note and Gap Account

## Predicted before the review (2026-12-08, before any reviewer saw the packet)
I expect a reviewer to find:
P1. The gate can never approve anything for this candidate: every Anthropic posting escalates on the same boilerplate sentence, so the gate is safe but useless as built.
P2. My approvals were too fast (about 1 minute and 16 seconds for 8 items); the gate cannot tell a real review from a "y".
P3. Filter v1.1 still keeps a keyword-only match (RL Security), and the "remote" false friend still passes A2.
P4. The skip rate is a weak health metric: 98% skipped while an error remains.
P5. The evaluation set comes from the same boards and my own earlier labels, so it may share my blind spots.
P6. The link checker only checks that a phrase appears in the target, not that the target means what the link says.

## Review
Reviewer: **Claude as reviewer** (`claude -p`, fresh session in /tmp, **no repo access**, given only the text of APPROVAL, REGISTER, CONTROLLED_FAILURE, EVAL_REPORT, CLAIM_GRAPH and packet/), 2026-12-09 03:51 UTC: review/audit_review_2026-12-09T0351Z.md.
It returned 42 findings (A1–A10, B1–B9, C1–C8, D1–D6, E1–E9). **My predictions it confirmed:** P1 (A5, B8), P2 (A3, D2), P3 (C7), P4 (C1), P5 (C2), P6 (B1). **It found what I did not predict:** A1, A2, A4, B4, B6, B7, E3, E9, and others below.

## My judgment of each finding
| finding | my judgment | why (evidence) |
|---|---|---|
| A1 agent can write its own approval | **genuine** | approvals/approvals.jsonl is in a writable folder; nothing signs a line |
| A2 fingerprint does not cover eval set, gate_config or filter | **genuine** | changing them changes the gate's answer under the same yes |
| A3, D2 the budget counts items, not effort | **genuine** (my P2) | my two approvals took ~1 min and 16 s for 8 items; caught only by me |
| A4 17 items vs a budget of 8 | **genuine** | the 9 deferred items have no path except a new proposal |
| A5, D6 escalation can never be cleared | **genuine** (my P1) | no record format for an advisor's answer; APPROVE was never reached or tested |
| A6 nothing reads APPROVE | **genuine, by design** | the agent never acts; the gate controls me, not code. Stated now in packet/05 |
| A7 liveness wording differs | **genuine (documentation)** | scripts/gate_check.py does re-check (recheck_liveness); APPROVAL §2.6 does not say so; amended below |
| A8, D4 3xx/429/5xx undefined | **partly false-positive** | the code maps them to unknown → DEFER (Claude Code build choice #18); APPROVAL does not say so; amended below |
| A9 precedence, empty proposal | **genuine (minor)** | precedence lives in the code only; an empty proposal was not tested |
| A10 STOP only partly tested | **partly false-positive** | tests/test_js5_gate.py::test_stop_file_defers_everything exists; a STOP created mid-run is untested, and the agent could delete STOP |
| B1 link checks verify a string | **genuine** (my P6) | |
| B2 "written before" is self-dated | **false-positive, by evidence the reviewer could not see** | commit order: APPROVAL.md ecd3ea23 22:25 before gate.py 954ab597 22:40; the CONTROLLED_FAILURE prediction cc12ee8e 22:41 before the trigger 5ea590e3 22:46 |
| B3 claims and checks typed by hand | **genuine** | the predicates are mine; CLAIM_GRAPH's "nothing typed by hand" overstated it; corrected |
| B4 C10 vs worker B | **genuine** | worker B calls Anthropic's API through `claude -p`, outside the allow-list. It was skipped in the JS5 run, but it is part of the agent; C10 is narrowed |
| B5 the injection test misses the LLM | **partly genuine** | in JS4 worker B did read the planted text and did not obey it (JS4 WORKERS.md); in JS5 the filter rejected it first |
| B6 checks were guaranteed to fire | **genuine** | I chose an already-dead posting; a swap to a live posting was not tested |
| B7 "as predicted" despite a third reason; no rebuild | **genuine** | corrected in CONTROLLED_FAILURE.md |
| B8 escalation fires on boilerplate | **genuine** (my P1) | all 17 items are greenhouse:anthropic |
| B9 UTC vs ET date | **genuine (minor)** | C11 now says "2026-12-09 UTC" |
| C1 no should-keep items; a reject-all filter passes | **genuine** | |
| C2 eval overlaps the filter's design data | **genuine** (my P5) | |
| C3 skips for the wrong reason count | **genuine** | EVAL_REPORT findings 2 and 4 |
| C4 dead items were not in the live pipeline | **genuine** | they come from saved 2026-11-19 text |
| C5 a single 404 is treated as decisive | **genuine** | EVAL_REPORT finding 4 shows it |
| C6 eval covers one board | **genuine** | |
| C7 the "remote" false friend is still open | **genuine** (my P3) | |
| C8 the memory timestamp comes from the board list | **genuine, by design** | memory's observation is the board fetch |
| D1, D3, D5 | **genuine** | follow from A1, A2 |
| E1 names in posting text republished | **genuine** | |
| E2 email-only measurement | **genuine** | names were not measured |
| E3 transcripts are not "machine only" | **genuine** | claude.ai conversations are on Anthropic's servers; REGISTER corrected |
| E4 data sent to Claude not registered | **genuine** | REGISTER now lists it |
| E5 deletion planned, not done | **genuine** | |
| E6 one person holds every role | **genuine** | |
| E7 real use would bring data the register excludes | **genuine** | this shapes my decision |
| E8 "no such code exists" asserted | **false-positive, by evidence** | repository search for send/apply code: evidence/no_send_code_search_2026-12-08.txt |
| E9 broken Mermaid id | **genuine** | fixed in scripts/claim_graph.py |

## Gap Account
A reviewer of this kind (a language model, fresh session, given only the text of my documents) could never reach:
1. **Time.** It cannot see commit order, so every "written before" looked self-dated to it (B2). Order is in git, not in the text.
2. **Whether code does what documents say.** It ran nothing and read no code, so it guessed where code and docs agree (A8, A10, E8) or disagree (A7).
3. **Whether I actually read anything.** It saw my own admission of 16-second approvals; without that sentence, an approval record looks identical either way.
4. **The world.** Whether a posting is really open, whether Anthropic would sponsor this candidate, whether a "live" 200 page still accepts applications.
5. **The candidate.** What Ananya would want, or consent to. She is fictional; a real candidate's answer is the one thing the escalation gate needs, and no reviewer can supply it.
6. **Its own blind spots, shared with my builders.** The reviewer is the same model family that wrote my code (Claude Code) and judged postings (worker B), so errors we share would not look like errors to it.
7. **What happened off the record.** Anything I did not write down (in JS3, Codex's unrequested work was found only because I looked at git status).
