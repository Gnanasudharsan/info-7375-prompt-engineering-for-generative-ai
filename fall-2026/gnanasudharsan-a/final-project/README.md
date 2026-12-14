# DecisionTrace — a supervised decision-memory agent

INFO 7375 Final Project · Gnanasudharsan Ashokumar · Fall 2026 · Language: Python

> **Status (2026-12-10): gate only.** The six pre-build documents and the contract tests exist. **No implementation exists yet**, so every test fails with `ModuleNotFoundError`. That's expected, and it's the point of this commit.

DecisionTrace answers "why did we decide X, and where does it stand now?" over a fictional company's meeting notes, tickets and emails. Every claim is checked against its source in plain Python, and nothing reaches the decision register until I approve exactly what I was shown.

## Where the agentic parts live (planned; becomes past tense once built)
| Part | Where |
|---|---|
| Loop with exits and a budget | `decisiontrace/loop.py` · [plan.md](packet/plan.md) |
| Tools + permission policy in code | `decisiontrace/tools.py`, `policy.py` · [action-surface-map.md](packet/action-surface-map.md) |
| State | ledger, proposals, `approvals.jsonl`, `register.jsonl` |
| Stop condition that isn't the model's | `decisiontrace/verify.py`, `status.py` |
| Human gate | `decisiontrace/gate.py`, `register.py` · [gates.md](packet/gates.md) |

## Toolchain
Python ▶ (version) · pytest 8.4.2 · macOS ▶ (version) · Claude Code ▶ (version)

## Commands (gate stage)
```bash
git clone https://github.com/Gnanasudharsan/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/gnanasudharsan-a/final-project
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
python -m pytest        # today: 74 tests, all failing (no implementation yet)
```

## Packet
Written so far: [01 brief](packet/brief.md) · [02 data boundary](packet/data-boundary.md) · [03 action-surface map](packet/action-surface-map.md) · [04 plan](packet/plan.md) · [05 gates](packet/gates.md) · [06 pre-mortem](packet/pre-mortem.md)
Not written yet: 07 evidence · 08 artifact · 09 audit note · 10 transfer reflection
