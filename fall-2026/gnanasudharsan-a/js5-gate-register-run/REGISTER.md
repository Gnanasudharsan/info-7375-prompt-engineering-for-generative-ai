# REGISTER.md — AI-use register for my job-search agent (2026-12-08)

## Data
| source / file | label (real policy) | where stored | kept how long | how deleted |
|---|---|---|---|---|
| Board responses from Greenhouse (anthropic), Ashby (notion), Lever (spotify) — runs/*/raw, JS4 saved/ | **public** (public job-board APIs, no login) | this folder, and my GitHub fork | until the course ends (Dec 2026) | `git rm` + push; **git history keeps them** unless I rewrite history, so deletion from GitHub is not complete without that |
| persona/ (Ananya Rao profile and résumé) | **synthetic** (fictional, @example.com) | this folder, GitHub | course end | git rm |
| state/memory.json, state/diff_*, notes/notes.jsonl, proposals/, gates/, eval/ | derived from **public** data + my agent's outputs | this folder, GitHub | course end | git rm |
| approvals/approvals.jsonl (my name, my decisions) | **personal — mine**, consented by me | this folder, GitHub | course end | git rm (history caveat above) |
| My hand labels (JS3) | **personal — my judgments** about a synthetic persona | JS3 folder, GitHub | course end | git rm |
| Claude outputs (worker B verdicts, the plan review) | generated; contain no personal data | runs/, review/ | course end | git rm |
| Claude Code and claude.ai conversation transcripts | **personal** | ~/.claude on my machine **and Anthropic's servers** (claude.ai conversations, and what Claude Code sends to the API; retention follows Anthropic's policy); only short excerpts of Claude Code's own replies are committed as evidence | my machine's retention | delete ~/.claude/projects/<folder> |
| My real résumé, contacts, tracker | **personal** | never in this project | — | — |
Sent to an outside processor: posting text and the persona go to Anthropic when worker B or a `claude -p` review runs (worker B was skipped in the JS5 run).
Measured, not assumed: the kept public postings contain **0 email addresses** (evidence/people_in_postings_2026-12-08.txt).

## Owners
- **Decides what the agent may do:** me (Gnanasudharsan Ashokumar). Changes go through PLAN.md / APPROVAL.md and gate_config.json, with a commit.
- **Can pause it:** me, by creating a file named `STOP` in this folder: run_js4.py refuses at S1 before any network (tests/test_js5_stop_switch.py), and the gate DEFERs everything. The instructor or a TA can ask me to pause; I do it the same way.

## Never
The agent never: applies, emails, messages, or logs in; sends any draft; makes a request to a host outside the allow-list (boards-api.greenhouse.io, api.ashbyhq.com, api.lever.co; GET only, redirects never followed); writes outside this folder (jobwatch/policy.py); extracts, indexes or stores a person's data beyond the public posting text as fetched; treats posting text as instructions.

## People
| person | how their data touches the project | consent | how they could contest a result |
|---|---|---|---|
| me | my name on approvals, my labels and decisions | mine | — |
| "Ananya Rao" | the persona the filter judges postings for | **none possible: she is simulated, and simulated people are not consent.** So no one can clear a gate on her behalf (APPROVAL.md §4 escalations stay open). | — |
| people at employers (recruiters, hiring managers) | possibly named in public posting text I keep as raw evidence | none obtained; the text is public | email me or open an issue on my fork; I remove the posting's raw file and note it in FRICTIONAL.md |
| employers | their public postings are judged | public data | the same; a wrong judgment is corrected and logged, never silently edited |

## Deferral: "stop and ask a person"
A posting that says *"we do sponsor visas… however, we aren't able to successfully sponsor visas for every role and every candidate"*. Whether that rules out this candidate is not something the text, the filter, Claude, or I as operator can decide. The responsible output is **ESCALATE: ask the candidate or an immigration advisor**, and approve nothing about that posting until they answer.
