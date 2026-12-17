"""G1, the human gate (packet/gates.md).

A proposal is a verified answer plus what the approver sees ('display'), the
SHA-256 of every cited document (and of the decision's ticket document), and
the SHA-256 of the config. The approver's decision is bound to

    fingerprint = sha256(display shown + source hashes + config hash)

so a yes stops counting if the text, a source or the config changes.

Contract 5 (audit R1): the display must still render from the answer and the
proposal_id must still hash the answer, so the yes also covers the answer that
gets written. A proposal failing either is refused as "proposal_tampered".
"""
import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from .corpus import CorpusError, doc_sha256
from .status import find_ticket_doc
from .verify import verify_answer

DECISIONS = ("approve", "refuse", "defer")


@dataclass
class GateResult:
    allowed: bool
    reasons: list = field(default_factory=list)
    proposal_id: str | None = None
    fingerprint: str | None = None
    checked_at: str | None = None


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def config_sha256(config):
    """Hash of the config dict as canonical JSON (decision b: not the file's bytes)."""
    return _sha(_canonical(config))


def _render(answer):
    d = answer["decision"]
    lines = [f"Question: {answer['question']}"]
    if d is not None:
        lines += [
            f"Decision: {d['summary']}",
            f"Work status: {d['work_status']}",
            f"Ticket: {d['ticket'] if d['ticket'] is not None else '(none cited)'}",
        ]
    else:
        lines.append("Decision: (none)")
    lines.append("Claims:")
    for i, c in enumerate(answer["claims"], 1):
        lines += [
            f"  [{i}] {c['text']}",
            f"      Document: {c['doc_id']}",
            f"      Date: {c.get('date', '(not given)')}",
            f'      Quote: "{c["quote"]}"',
        ]
    return "\n".join(lines) + "\n"


def make_proposal(answer, root, config):
    """Build a proposal from a verified, non-abstaining answer. Raises ValueError otherwise."""
    v = verify_answer(answer, root)
    if not v.passed:
        raise ValueError(f"answer is not verified: {v.failures}")
    if answer["abstain"]:
        raise ValueError("an abstention is not a proposal")

    doc_ids = {c["doc_id"] for c in answer["claims"]}
    d = answer["decision"]
    if d is not None and d["ticket"] is not None:
        doc_ids.add(find_ticket_doc(root, d["ticket"]))  # verified, so it exists
    return {
        "proposal_id": _sha(_canonical(answer)),
        "answer": json.loads(json.dumps(answer)),
        "display": _render(answer),
        "sources": {doc_id: doc_sha256(root, doc_id) for doc_id in sorted(doc_ids)},
        "config_sha256": config_sha256(config),
    }


def proposal_intact(proposal):
    """True only if proposal_id hashes the answer and the display renders from it."""
    try:
        answer = proposal["answer"]
        return (proposal["proposal_id"] == _sha(_canonical(answer))
                and proposal["display"] == _render(answer))
    except (KeyError, TypeError, AttributeError):
        return False


def _fingerprint_of(display, sources, config_hash):
    return _sha(_canonical({"display": display, "sources": sources, "config_sha256": config_hash}))


def fingerprint(proposal):
    return _fingerprint_of(proposal["display"], proposal["sources"], proposal["config_sha256"])


def record_decision(proposal, approver, decision, shown_display, now, approvals_path):
    """Append the approver's decision, bound to the fingerprint of what they were shown."""
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}, not {decision!r}")
    if not isinstance(approver, str) or not approver:
        raise ValueError("approver is required")
    record = {
        "proposal_id": proposal["proposal_id"],
        "fingerprint": _fingerprint_of(shown_display, proposal["sources"], proposal["config_sha256"]),
        "approver": approver,
        "decision": decision,
        "at": now.isoformat(),
    }
    path = Path(approvals_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def _latest_decision(approvals_path, proposal_id):
    """The last line for this proposal in file order (the latest decision wins)."""
    path = Path(approvals_path)
    if not path.exists():
        return None
    latest = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("proposal_id") == proposal_id:
            latest = rec
    return latest


def check_apply(proposal, approvals_path, root, config, now):
    """Every reason the register write must be refused; allowed only if there are none."""
    fp = fingerprint(proposal)
    reasons = []
    if not proposal_intact(proposal):
        reasons.append("proposal_tampered")
    rec = _latest_decision(approvals_path, proposal["proposal_id"])
    if rec is None:
        reasons.append("no_decision")
    else:
        if rec["decision"] == "refuse":
            reasons.append("refused")
        elif rec["decision"] == "defer":
            reasons.append("deferred")
        if rec["approver"] != config.get("approver"):
            reasons.append("wrong_approver")
        if rec["fingerprint"] != fp:
            reasons.append("fingerprint_mismatch")
        hours = config.get("approval_expiry_hours")
        if now - datetime.fromisoformat(rec["at"]) > timedelta(hours=hours):
            reasons.append("expired")

    for doc_id, sha in proposal["sources"].items():
        try:
            current = doc_sha256(root, doc_id)
        except CorpusError:
            current = None
        if current != sha:
            reasons.append("source_changed")
            break
    if config_sha256(config) != proposal["config_sha256"]:
        reasons.append("config_changed")

    return GateResult(
        allowed=not reasons,
        reasons=reasons,
        proposal_id=proposal["proposal_id"],
        fingerprint=fp,
        checked_at=now.isoformat(),
    )
