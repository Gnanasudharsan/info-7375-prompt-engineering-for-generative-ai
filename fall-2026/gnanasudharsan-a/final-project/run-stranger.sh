#!/bin/bash
# DecisionTrace stranger run: runs the README's commands in order and says what to expect.
# Run it from inside the final-project folder:   bash run-stranger.sh

step() { echo; echo "=================================================================="; echo ">>> $1"; echo ">>> EXPECTED: $2"; echo "=================================================================="; }

if [ ! -f README.md ] || [ ! -d decisiontrace ]; then
  echo "Please run this from inside the final-project folder (it has README.md and decisiontrace/)."; exit 1
fi

echo "Date: $(date)"; echo "System: $(uname -sr)"; echo "Python: $(python3 --version 2>&1)"

# start clean, so the script can be run more than once
rm -rf /tmp/replays/dev /tmp/dev-replay runs/stranger-cf runs/stranger-gate /tmp/stranger-register.jsonl /tmp/stranger-approvals.jsonl /tmp/stranger-reviews.jsonl

step "1. Create a virtual environment and install" "pytest installs without errors"
python3 -m venv .venv && source .venv/bin/activate && pip install -q -r requirements.txt && echo "install OK"

step "2. Run the tests" "166 passed"
python -m pytest | tail -1

step "3. Replay the recorded dev evaluation (no Claude login needed)" "passed: 12/12"
mkdir -p /tmp/replays/dev
for f in evals/dev-01-prompt-v1/runs/*/model_replies.jsonl; do cp "$f" /tmp/replays/dev/$(basename $(dirname "$f")).jsonl; done
python -m decisiontrace eval questions/dev.jsonl --model replay-dir:/tmp/replays/dev --out /tmp/dev-replay | tail -2

step "4. Replay the controlled failure (an answer altered on purpose to say the work is done)" "outcome: abstained"
python -m decisiontrace ask "What is the current status of the migration from PostgreSQL to DynamoDB?" --model replay:evidence/controlled_failure/tampered_d01.jsonl --run-id stranger-cf

step "5. Human gate: build a proposal" "outcome: verified"
python -m decisiontrace ask "What is the current status of the migration from PostgreSQL to DynamoDB?" --model replay:evals/dev-01-prompt-v1/runs/d01/model_replies.jsonl --run-id stranger-gate

step "6. Try to write it BEFORE anyone approves" "refused: no_decision"
python -m decisiontrace apply runs/stranger-gate/proposal.json --register /tmp/stranger-register.jsonl --approvals /tmp/stranger-approvals.jsonl

step "7. YOUR TURN: read the screen, then type approve, refuse or defer" "recorded: ..."
python -m decisiontrace approve runs/stranger-gate/proposal.json --approvals /tmp/stranger-approvals.jsonl --reviews /tmp/stranger-reviews.jsonl

step "8. Try to write it again" "written: ... if you approved; refused: ... if you refused or deferred"
python -m decisiontrace apply runs/stranger-gate/proposal.json --register /tmp/stranger-register.jsonl --approvals /tmp/stranger-approvals.jsonl

echo; echo "DONE. Thank you! Your output is saved in stranger-output.txt in your home folder."
