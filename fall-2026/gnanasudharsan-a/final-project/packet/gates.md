# Gates

> Drafted by Claude (claude.ai chat, 2026-12-10). Decisions mine, 2026-12-14.

## G1 — Register approval (the human gate)
- **What needs it:** the only write that matters, appending a decision to `register.jsonl`.
- **What I see:** `proposal["display"]`, a deterministic text with the decision summary, `work_status`, the ticket, and every claim with its document, date and exact quote. I see the quotes, not a summary of them.
- **What my decision is bound to:** `fingerprint = sha256(display I was shown + every cited document's SHA-256 + the SHA-256 of the loaded config as canonical JSON)`. The config hash is of the parsed settings, not the file's bytes (audit R8). If the text, any cited source or the config changes, my yes stops counting (`fingerprint_mismatch`, `source_changed`, `config_changed`).
- **Choices:** approve, refuse or defer. Any other word is rejected. The latest decision for a proposal wins.
- **Proposal intact (since Contract 5, audit R1):** the display must render from the answer that gets written, and the proposal's id must hash that answer, or `apply` refuses with `proposal_tampered`.
- **Who:** the decision is *labeled* with `approver` from `gate_config.json` (`gnanasudharsan`). Nothing authenticates the person typing: whoever runs `approve` in a terminal is recorded under that name (audit R2; Gap Account).
- **Expiry:** 24 hours. After that → `expired`.
- **While pending or deferred:** nothing is written. The proposal waits and expires.
- **Rollback limit:** an applied entry is never deleted. A correction is a new retraction entry (still to be built). A repeated apply is refused (`DuplicateEntry`).
- **My own review minimum:** I open every cited document and read each quote in context before approving, and I record how long each review took. (In JS5 I approved 8 items in 16 seconds and had to revoke the approval.)
- **Tests:** `tests/test_gate.py`, written before the gate code.

## G2 — STOP
A `STOP` file stops the loop before the next model call (`tests/test_loop.py::test_stop_file_stops_before_any_model_call`). The agent has no tool that can delete it.

## G3 — Held-out seal
The SHA-256 of `questions/heldout.jsonl` gets committed before any tuning. The held-out run happens once, after a commit tagged as the freeze. Breaking the seal (running held-out during tuning) has to be reported in the eval report, not hidden. **What the code enforces:** a set whose hash matches the seal runs only with `--heldout`, and only in full. **What only git history shows:** that it ran once (one held-out folder, commit `55c9221`). Editing the seal file or the questions would defeat the check (audit R7).

## G4 — Controlled-failure review
After the staged failure (prediction in [pre-mortem.md](pre-mortem.md), F1), I review the trace myself **before** any recovery, and the recovered run goes through G1 again.

## Gate records to keep
`approvals.jsonl`, `reviews.jsonl`, `register.jsonl`, and the printed `check_apply` results saved under `evidence/controlled_failure/` (see [evidence.md](evidence.md)). The code prints `check_apply` results but does not write them to files (audit R16).
