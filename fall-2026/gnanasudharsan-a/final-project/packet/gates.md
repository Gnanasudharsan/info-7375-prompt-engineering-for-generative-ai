# Gates

> Drafted by Claude (claude.ai chat, 2026-12-10). Edited and owned by me on: ▶ YOUR CALL.

## G1 — Register approval (the human gate)
- **What needs it:** the only write that matters, appending a decision to `register.jsonl`.
- **What I see:** `proposal["display"]`, a deterministic text with the decision summary, `work_status`, the ticket, and every claim with its document, date and exact quote. I see the quotes, not a summary of them.
- **What my decision is bound to:** `fingerprint = sha256(display I was shown + every cited document's SHA-256 + gate_config.json's SHA-256)`. If the text, any cited source or the config changes, my yes stops counting (`fingerprint_mismatch`, `source_changed`, `config_changed`).
- **Choices:** approve, refuse or defer. Any other word is rejected. The latest decision for a proposal wins.
- **Who:** only `approver` in `gate_config.json` (▶ YOUR CALL: confirm `gnanasudharsan`).
- **Expiry:** 24 hours (▶ YOUR CALL). After that → `expired`.
- **While pending or deferred:** nothing is written. The proposal waits and expires.
- **Rollback limit:** an applied entry is never deleted. A correction is a new retraction entry (still to be built). A repeated apply is refused (`DuplicateEntry`).
- **My own review budget:** ▶ YOUR CALL. In JS5 I approved 8 items in 16 seconds and had to revoke the approval. Set a minimum (for example, I open every cited document for every proposal) and record how long each review took.
- **Tests:** `tests/test_gate.py`, written before the gate code.

## G2 — STOP
A `STOP` file stops the loop before the next model call (`tests/test_loop.py::test_stop_file_stops_before_any_model_call`). The agent has no tool that can delete it.

## G3 — Held-out seal
The SHA-256 of `questions/heldout.jsonl` gets committed before any tuning. The held-out run happens once, after a commit tagged as the freeze. Breaking the seal (running held-out during tuning) has to be reported in the eval report, not hidden.

## G4 — Controlled-failure review
After the staged failure (prediction in [pre-mortem.md](pre-mortem.md), F1), I review the trace myself **before** any recovery, and the recovered run goes through G1 again.

## Gate records to keep
`approvals.jsonl`, every `check_apply` result (`gates/<proposal>_<time>.json`), and the commands that produced them, in evidence.md (not written yet).
