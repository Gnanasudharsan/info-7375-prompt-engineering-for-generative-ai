"""The decision register: append-only, and written only here.

append_entry() refuses unless it holds an allowing GateResult for this exact
proposal. Entries are never deleted; a correction will be a retraction entry.

KNOWN LIMITATION (Gap Account): append_entry trusts the GateResult it is given.
It does not re-hash the sources or re-read approvals.jsonl, so a document
edited between check_apply() and append_entry() is not caught here.

Contract 5 (audit R1): the proposal's own integrity (proposal_id and display
both derived from the answer) is re-checked here, so a proposal edited after
check_apply() is refused even when handed an allowing GateResult.
"""
import json
from pathlib import Path

from .gate import fingerprint, proposal_intact


class GateRefused(Exception):
    pass


class DuplicateEntry(Exception):
    pass


def _existing_ids(path):
    if not path.exists():
        return set()
    return {
        json.loads(line).get("proposal_id")
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def append_entry(path, proposal, gate_result):
    path = Path(path)
    if not proposal_intact(proposal):
        raise GateRefused("proposal_tampered")
    fp = fingerprint(proposal)
    if not gate_result.allowed:
        raise GateRefused(f"gate refused: {gate_result.reasons}")
    if gate_result.fingerprint != fp or gate_result.proposal_id != proposal["proposal_id"]:
        raise GateRefused("gate result belongs to a different proposal")
    if proposal["proposal_id"] in _existing_ids(path):
        raise DuplicateEntry(proposal["proposal_id"])

    answer = proposal["answer"]
    entry = {
        "proposal_id": proposal["proposal_id"],
        "fingerprint": fp,
        "question": answer["question"],
        "decision": answer["decision"],
        "claims": answer["claims"],
        "sources": proposal["sources"],
        "config_sha256": proposal["config_sha256"],
        "applied_at": gate_result.checked_at,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry
