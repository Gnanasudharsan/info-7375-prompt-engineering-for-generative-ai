# Controlled failure (written 2026-12-08, before it is triggered)

## Prediction
**The failure:** after I approve a proposal, one of its postings is swapped for a posting that is already gone (as if the shortlist changed under an old yes).
**The independent checks that should catch it**, neither of which is the proposal writer or my approval record:
1. the gate recomputes the proposal's fingerprint and finds it differs from the one I approved → REFUSE `fingerprint_mismatch`;
2. the gate's own liveness re-check (a fresh per-posting API request, not the run's board list) finds the swapped posting gone (HTTP 404).
**Expected:** REFUSE, with both reasons; no approved items.
**Reviewed recovery I plan:** discard the altered copy; rebuild the proposal from the run's files (its sha256 must equal the original); I re-review and re-approve; run the gate again and record what it says.

## Triggered and observed
- **Triggered** 2026-12-08 ~22:44 ET: copied proposals/20261209T034220Z-live.json, swapped item 0's id for 5098092008 (dead since 2026-11-30), labeled
  `controlled_failure: TRIGGERED ON PURPOSE` (evidence/controlled_failure/20261209T034220Z-live_TAMPERED.json).
- **Caught:** gate_check → **REFUSE** with `fingerprint_mismatch` (check 1) and `item_gone` (check 2, a fresh per-posting request answered 404), plus
  `reviewed_item_not_in_proposal` (evidence/controlled_failure_trigger_2026-12-08.txt). The two predicted reasons appeared; the third was **not predicted**. The planned rebuild from run files was not done: I verified the untouched original by its committed sha256 instead.
- **Reviewed recovery:** the altered copy was moved out of proposals/; the original's sha256 equals the committed one (evidence/controlled_failure_original_sha.txt);
  I reviewed the failure and the restoration (the hashes match; the gate output shows no fingerprint or liveness failure, evidence/controlled_failure_recovery_gate_2026-12-08.txt). I also re-approved the items, but that took 16 seconds for 8 items (22:45:25–22:45:41),
  so it is not an honest item review, and I revoked both fast approvals afterwards (see below); the remaining REFUSE is the real eval finding (RL Security on the shortlist), and every item is still escalated.

- **Revoked:** both approvals (22:43 and 22:45) were faster than my own attention budget, so I appended a revocation line; gate_check then refuses with `revoked` (evidence/revocation_gate_2026-12-08.txt). This is APPROVAL.md §2's "stops counting" path, used for real.
