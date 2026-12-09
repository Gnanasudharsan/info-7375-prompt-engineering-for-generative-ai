# Controlled failure (written 2026-12-08, before it is triggered)

## Prediction
**The failure:** after I approve a proposal, one of its postings is swapped for a posting that is already gone (as if the shortlist changed under an old yes).
**The independent checks that should catch it**, neither of which is the proposal writer or my approval record:
1. the gate recomputes the proposal's fingerprint and finds it differs from the one I approved → REFUSE `fingerprint_mismatch`;
2. the gate's own liveness re-check (a fresh per-posting API request, not the run's board list) finds the swapped posting gone (HTTP 404).
**Expected:** REFUSE, with both reasons; no approved items.
**Reviewed recovery I plan:** discard the altered copy; rebuild the proposal from the run's files (its sha256 must equal the original); I re-review and re-approve; run the gate again and record what it says.

## Triggered and observed
(filled in after the trigger, with file paths)
