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
(the reviewer, the date, and the saved response; filled in after the review)

## My judgment of each finding
(genuine or false-positive, with my reason; filled in after reading the review)

## Gap Account
(what a reviewer of this kind could never reach; written last)
