# 5. Gates
| gate | who clears it | result in this run |
|---|---|---|
| approval (APPROVAL.md) | me (the only allowed approver) | REFUSE: an eval item on the shortlist; then revoked |
| escalation (ambiguous sponsorship) | the candidate or an immigration advisor | **not cleared**: 17 of 17 escalated; the candidate is fictional |
| pause (STOP) | me | not used in the run; tested |
| this link claims | link | the target must contain |
|---|---|---|
| a yes is bound to a fingerprint | [APPROVAL.md](../APPROVAL.md) | `fingerprint = sha256` |
| the gate refused this run's proposal | [gate record](../gates/20261209T034220Z-live_20261209T034335Z.json) | `REFUSE` |
| the approval was revoked and stopped counting | [gate record](../gates/20261209T034220Z-live_20261209T034635Z.json) | `revoked` |
Nothing in the code reads an APPROVE: the agent never acts (it cannot apply, email or message), so the gate controls **me**, the person who would act on the shortlist, not a downstream program (AUDIT.md A6).
