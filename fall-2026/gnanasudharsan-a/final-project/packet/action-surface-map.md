# Action-surface map

> Drafted by Claude (claude.ai chat, 2026-12-10). Decisions mine, 2026-12-14.

Capability (what the code can do) is kept separate from authority (who may make it happen).

| Capability | Kind | Authority needed | Enforced where | External? Reversible? |
|---|---|---|---|---|
| `search_docs`, `read_doc`, `get_ticket_status`, `timeline` | read `corpus/` | none beyond running a question; `investigate` phase only | `policy.check_tool_call` + corpus containment (`tests/test_policy.py`) | local; nothing changes |
| model call (`claude -p`) | **send**: question + excerpts to Anthropic | my Claude Code login; synthetic data only | budget in `loop.Budget`; data boundary ([02](data-boundary.md)) | external; a sent prompt can't be unsent |
| write `runs/<id>/ledger.jsonl` | write, the agent's own record | automatic | `loop.run` | local; deletable |
| write a proposal | write, no effect on the register | automatic, only after `verified` | `loop.run` + `verify.verify_answer` | local |
| record approve / refuse / defer | write `approvals.jsonl` | **me only**, through the interactive `approve` command | the agent has **no tool** for it (`tests/test_policy.py`) | local |
| `register_append` | write `register.jsonl` | an allowing gate: my approval, matching fingerprint, unexpired, sources and config unchanged | `gate.check_apply` + `register.append_entry` (`tests/test_gate.py`); denied during `investigate`. The policy's `apply` phase is unused: `apply` calls `check_apply` and `append_entry` directly (audit R17) | local; duplicates refused; retraction planned, not built (audit R15). `apply --corpus` is chosen by whoever runs it, so pointing it at an unedited copy defeats `source_changed` (audit R8) |
| STOP | blocks every step | me (create a `STOP` file) | checked at the start of every loop step (`tests/test_loop.py`) | local |
| send email / Slack / Jira, HTTP, shell, delete | — | — | **not in the code at all**. The policy denies unknown tools (`unknown_tool`), and the source scan in `tests/test_contract2_core.py::test_no_network_send_or_delete_code_in_package` fails if such code appears | — |

## Fixes for gaps my JS5 audit found
- **A2:** the fingerprint didn't cover config or sources. Here it covers the shown text, every cited document's SHA-256, and the loaded config (canonical JSON, not the file's bytes).
- **A6:** no code read an APPROVE, so the gate controlled only me. Here `register.append_entry` refuses without an allowing gate result.
- **A1 (still open):** the agent could write its own approval. Here the agent has no tool that touches `approvals.jsonl`. **But any local process I run can still edit that file, and approval lines aren't signed.** That goes in the Gap Account.
