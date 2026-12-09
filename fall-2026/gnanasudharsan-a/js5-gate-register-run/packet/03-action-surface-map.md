# 3. Action-surface map
| action | allowed? | where enforced |
|---|---|---|
| GET to boards-api.greenhouse.io, api.ashbyhq.com, api.lever.co | yes | jobwatch/policy.py |
| any other host, any method but GET, following a redirect | no | policy.py, transport.py |
| write inside this folder (runs, state, proposals, approvals, gates, eval) | yes | policy.py |
| apply, email, message, log in, send a draft | never | no such code exists; REGISTER "Never" |
| run while paused | no | STOP file, tested |
| this link claims | link | the target must contain |
|---|---|---|
| only three hosts are allowed | [policy.py](../jobwatch/policy.py) | `ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io"` |
| only GET is allowed | [policy.py](../jobwatch/policy.py) | `ALLOWED_METHODS = frozenset({"GET"})` |
| the never-list | [REGISTER.md](../REGISTER.md) | `## Never` |
| the pause switch is tested | [STOP test](../tests/test_js5_stop_switch.py) | `def test_stop_file_refuses_the_run_before_network` |
