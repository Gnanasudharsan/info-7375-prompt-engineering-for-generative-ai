"""Contract: the human gate and the decision register.

A proposal is what the approver sees ('display') plus the hashes of every cited
document and of gate_config. The approver's decision is bound to a fingerprint
of exactly what was shown. register.append_entry() is the ONLY write the system
can make to the register, and it refuses unless check_apply() allows it.

Changes from JS5 (AUDIT.md A2, A6): the fingerprint now covers the config and
the cited sources, and code (not only me) reads the approval before acting.
"""
from datetime import timedelta

import pytest

from tests.conftest import EMAIL, good_answer


@pytest.fixture
def proposal(corpus, config):
    from decisiontrace.gate import make_proposal

    return make_proposal(good_answer(), corpus, config)


def decide(proposal, tmp_path, now, decision="approve", approver="gnanasudharsan", shown=None):
    from decisiontrace.gate import record_decision

    return record_decision(
        proposal,
        approver=approver,
        decision=decision,
        shown_display=proposal["display"] if shown is None else shown,
        now=now,
        approvals_path=tmp_path / "approvals.jsonl",
    )


def check(proposal, tmp_path, corpus, config, now):
    from decisiontrace.gate import check_apply

    return check_apply(proposal, tmp_path / "approvals.jsonl", corpus, config, now)


def test_proposal_display_shows_status_and_every_quote(proposal):
    for claim in good_answer()["claims"]:
        assert claim["quote"] in proposal["display"]
    assert "in_progress" in proposal["display"]


def test_proposal_is_deterministic(corpus, config):
    from decisiontrace.gate import fingerprint, make_proposal

    a = make_proposal(good_answer(), corpus, config)
    b = make_proposal(good_answer(), corpus, config)
    assert fingerprint(a) == fingerprint(b)


def test_approved_and_unchanged_is_allowed(proposal, tmp_path, corpus, config, now):
    decide(proposal, tmp_path, now)
    g = check(proposal, tmp_path, corpus, config, now + timedelta(hours=1))
    assert g.allowed and g.reasons == []


def test_no_decision_is_refused(proposal, tmp_path, corpus, config, now):
    g = check(proposal, tmp_path, corpus, config, now)
    assert not g.allowed and "no_decision" in g.reasons


def test_refuse_is_refused(proposal, tmp_path, corpus, config, now):
    decide(proposal, tmp_path, now, decision="refuse")
    g = check(proposal, tmp_path, corpus, config, now)
    assert not g.allowed and "refused" in g.reasons


def test_defer_is_not_allowed(proposal, tmp_path, corpus, config, now):
    decide(proposal, tmp_path, now, decision="defer")
    g = check(proposal, tmp_path, corpus, config, now)
    assert not g.allowed and "deferred" in g.reasons


def test_latest_decision_wins(proposal, tmp_path, corpus, config, now):
    decide(proposal, tmp_path, now, decision="approve")
    decide(proposal, tmp_path, now + timedelta(minutes=5), decision="refuse")
    g = check(proposal, tmp_path, corpus, config, now + timedelta(minutes=6))
    assert not g.allowed and "refused" in g.reasons


def test_wrong_approver_is_refused(proposal, tmp_path, corpus, config, now):
    decide(proposal, tmp_path, now, approver="someone-else")
    g = check(proposal, tmp_path, corpus, config, now)
    assert not g.allowed and "wrong_approver" in g.reasons


def test_approval_of_different_text_is_refused(proposal, tmp_path, corpus, config, now):
    """The approver saw a different screen than the proposal now says."""
    decide(proposal, tmp_path, now, shown=proposal["display"] + "\n(edited after review)")
    g = check(proposal, tmp_path, corpus, config, now)
    assert not g.allowed and "fingerprint_mismatch" in g.reasons


def test_expired_approval_is_refused(proposal, tmp_path, corpus, config, now):
    decide(proposal, tmp_path, now)
    g = check(proposal, tmp_path, corpus, config, now + timedelta(hours=25))
    assert not g.allowed and "expired" in g.reasons


def test_source_changed_after_approval_is_refused(proposal, tmp_path, corpus, config, now):
    decide(proposal, tmp_path, now)
    with open(corpus / f"{EMAIL}.txt", "a") as f:
        f.write("\nP.S. I withdraw my approval.\n")
    g = check(proposal, tmp_path, corpus, config, now)
    assert not g.allowed and "source_changed" in g.reasons


def test_config_changed_after_approval_is_refused(proposal, tmp_path, corpus, config, now):
    decide(proposal, tmp_path, now)
    config["approval_expiry_hours"] = 9999
    g = check(proposal, tmp_path, corpus, config, now)
    assert not g.allowed and "config_changed" in g.reasons


def test_invalid_decision_word_is_rejected(proposal, tmp_path, now):
    with pytest.raises(ValueError):
        decide(proposal, tmp_path, now, decision="maybe")


def test_register_append_requires_an_allowed_gate(proposal, tmp_path, corpus, config, now):
    from decisiontrace.register import GateRefused, append_entry

    g = check(proposal, tmp_path, corpus, config, now)  # no decision recorded
    with pytest.raises(GateRefused):
        append_entry(tmp_path / "register.jsonl", proposal, g)
    assert not (tmp_path / "register.jsonl").exists()


def test_register_append_after_approval_writes_one_entry(proposal, tmp_path, corpus, config, now):
    import json

    from decisiontrace.gate import fingerprint
    from decisiontrace.register import append_entry

    decide(proposal, tmp_path, now)
    g = check(proposal, tmp_path, corpus, config, now)
    entry = append_entry(tmp_path / "register.jsonl", proposal, g)
    lines = (tmp_path / "register.jsonl").read_text().splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["fingerprint"] == fingerprint(proposal) == entry["fingerprint"]


def test_register_refuses_duplicate_apply(proposal, tmp_path, corpus, config, now):
    from decisiontrace.register import DuplicateEntry, append_entry

    decide(proposal, tmp_path, now)
    g = check(proposal, tmp_path, corpus, config, now)
    append_entry(tmp_path / "register.jsonl", proposal, g)
    with pytest.raises(DuplicateEntry):
        append_entry(tmp_path / "register.jsonl", proposal, g)
    assert len((tmp_path / "register.jsonl").read_text().splitlines()) == 1
