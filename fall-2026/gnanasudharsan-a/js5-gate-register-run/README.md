# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run
INFO 7375, Gnanasudharsan Ashokumar. Persona: Ananya Rao (fictional). **Built on JS1–JS4** (started from js4-plan-evidence-memory at f092ef41). Language: Python.
**Note:** packet links into ../../js4-plan-evidence-memory/ resolve in the GitHub repo (same commit), not inside this zip, which holds only the JS5 folder.
**Read in this order:** APPROVAL.md → REGISTER.md → EVAL_REPORT.md → CONTROLLED_FAILURE.md → CLAIM_GRAPH.md → packet/ (01–10) → AUDIT.md → DECISION.md → FRICTIONAL.md → SOURCES.md.

## Toolchain
Python 3.15.2, pytest 8.4.2, macOS 27.2.1, git 2.54.0, Claude Code 2.1.33x (the gate build; `claude -p` for the audit review).

## Commands
```bash
git clone https://github.com/Gnanasudharsan/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/gnanasudharsan-a/js5-gate-register-run
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
python -m pytest -q                    # 229 tests, offline (includes the gate tests and the STOP test)
python scripts/claim_graph.py          # re-checks every report claim against its record, offline
python scripts/check_links.py          # opens every packet link and checks the target says what the link claims, offline
```
Already run (outputs committed; they use the network or need me at the keyboard):
`python scripts/run_js4.py --live --skip-worker-b` (the run) → `python scripts/make_proposal.py runs/<id>` → `python scripts/run_eval.py --run runs/<id>`
→ `python scripts/approve.py proposals/<id>.json` (interactive, me only) → `python scripts/gate_check.py proposals/<id>.json`.

## What ran (2026-12-08 ET / 2026-12-09 UTC)
Live run runs/20261209T034220Z-live (memory v2 → v3) → proposal of 17 postings → eval (skip 90% of the eval set, 98.2% of the run) → two approvals by me (both revoked as too fast) → gate **REFUSE** (an eval item on the shortlist; all 17 escalated). Fingerprint demo, and the controlled failure triggered on purpose (a labeled, tampered copy). Audit by `claude -p`. Nothing was ever applied for, emailed or sent.

## Sign-off — Job-Search Agent 5
**Checked**
- The gate's rules (fingerprint, expiry, scope, approver, eval, liveness, STOP, attention budget, escalation): tests/test_js5_gate.py, committed (776ba2fc) before the gate code existed (954ab597).
- The pause switch: tests/test_js5_stop_switch.py (the runner refuses at S1 before any network).
- One changed posting breaks an old yes: evidence/fingerprint_demo_2026-12-08.txt.
- The controlled failure: predicted (cc12ee8e, 22:41) before it was triggered (5ea590e3, 22:46), caught by the fingerprint and by a fresh liveness request: CONTROLLED_FAILURE.md.
- Every report claim against its record, by recomputation: scripts/claim_graph.py (11 supported; the orphan C12 removed).
- Every packet link against its target: scripts/check_links.py (0 broken).
- No send, apply or browser-automation code in the repository: evidence/no_send_code_search_2026-12-08.txt.

**How:** by tests I committed before reading Claude Code's gate code (drafted with Claude chat); by recomputation (claim_graph, check_links); by hand (both approvals, the revocation, the trigger, every audit judgment); with Claude's help for the gate code and scripts (Claude Code), the drafts of these documents (Claude chat), and the audit review (`claude -p`). SOURCES.md says which.

**Cleared by**
| gate | cleared by | result |
|---|---|---|
| approval | me (the only allowed approver) | given twice, **both revoked** (faster than my own attention budget) |
| evaluation set | the gate | **not cleared**: RL Security, which should be skipped, is on the shortlist |
| escalation (ambiguous sponsorship) | the candidate or an immigration advisor | **not cleared by anyone**: 17 of 17 escalated; the candidate is fictional |
| liveness at gate time | the gate's own re-check | cleared: all 17 live at 2026-12-09 03:43 UTC |
| pause (STOP) | me | not used in the run; tested |

**Not checked**
- The fingerprint does not cover the eval set, gate_config or the filter version; approval lines are not authenticated; review time is not checked (AUDIT A1–A3).
- A full APPROVE path end to end: no proposal ever reached APPROVE.
- A swap to a live posting; a STOP created mid-run; liveness for Ashby and Lever postings.
- Whether any public posting names a real person (only email addresses were measured).

**Not claiming:** that the shortlist contains the right jobs for the candidate (claim C12, removed); that any employer would sponsor her; that a 98% skip rate means the filter is correct; that the audit found everything; that this agent is ready for my real search. My decision is NARROW (DECISION.md).

**Signed:** Gnanasudharsan Ashokumar, 2026-12-08. I sign for the Checked items above; the escalation and evaluation gates were not cleared.
