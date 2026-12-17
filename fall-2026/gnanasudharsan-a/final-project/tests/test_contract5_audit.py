"""Contract 5 (2026-12-16): fixes for audit findings R1 and R11.
Written after the review (evidence/audit/review-claude-2026-12-16.md), before the fixes exist.

R1  The approver must approve what gets written. A proposal whose display no longer
    renders from its answer, or whose proposal_id no longer matches its answer, is
    refused with reason "proposal_tampered", by check_apply AND by append_entry (even
    when handed an allowing GateResult).
R11 The system, not the model, owns the question. `ask` builds the proposal from the
    answer with "question" set to the question that was asked; if the model wrote a
    different one, it is kept as proposal["model_question"], and `approve` prints it
    before the display so the approver sees it.
"""
import copy
import io
import json
from datetime import datetime, timedelta, timezone

import pytest

from tests.conftest import MAY_NOTES, good_answer

T0 = datetime(2026, 12, 16, 18, 0, tzinfo=timezone.utc)


@pytest.fixture
def approved(tmp_path, corpus, config, now):
    from decisiontrace.gate import make_proposal, record_decision

    proposal = make_proposal(good_answer(), corpus, config)
    record_decision(proposal, approver="gnanasudharsan", decision="approve",
                    shown_display=proposal["display"], now=now,
                    approvals_path=tmp_path / "approvals.jsonl")
    return proposal


def check(proposal, tmp_path, corpus, config, now):
    from decisiontrace.gate import check_apply

    return check_apply(proposal, tmp_path / "approvals.jsonl", corpus, config, now + timedelta(minutes=1))


def test_answer_edited_after_approval_is_refused(approved, tmp_path, corpus, config, now):
    """R1, reproduced 2026-12-16: work_status edited to 'done' after approval reached the register."""
    tampered = copy.deepcopy(approved)
    tampered["answer"]["decision"]["work_status"] = "done"
    tampered["answer"]["decision"]["summary"] = "MIGRATION COMPLETE"
    g = check(tampered, tmp_path, corpus, config, now)
    assert not g.allowed and "proposal_tampered" in g.reasons


def test_claim_edited_after_approval_is_refused(approved, tmp_path, corpus, config, now):
    tampered = copy.deepcopy(approved)
    tampered["answer"]["claims"][0]["text"] = "The CEO approved this personally."
    g = check(tampered, tmp_path, corpus, config, now)
    assert not g.allowed and "proposal_tampered" in g.reasons


def test_proposal_id_edited_is_refused(approved, tmp_path, corpus, config, now):
    tampered = copy.deepcopy(approved)
    tampered["proposal_id"] = "0" * 64
    g = check(tampered, tmp_path, corpus, config, now)
    assert not g.allowed and "proposal_tampered" in g.reasons


def test_untampered_proposal_is_still_allowed(approved, tmp_path, corpus, config, now):
    g = check(approved, tmp_path, corpus, config, now)
    assert g.allowed and g.reasons == []


def test_append_entry_refuses_a_tampered_proposal_even_with_an_allowing_result(approved, tmp_path, corpus, config, now):
    from decisiontrace.register import GateRefused, append_entry

    g = check(approved, tmp_path, corpus, config, now)
    assert g.allowed
    tampered = copy.deepcopy(approved)
    tampered["answer"]["decision"]["work_status"] = "done"
    with pytest.raises(GateRefused):
        append_entry(tmp_path / "register.jsonl", tampered, g)
    assert not (tmp_path / "register.jsonl").exists()


# ---- end to end through the CLI -------------------------------------------

def write_replay(path, answer):
    header = {"label": "SCRIPTED FIXTURE", "model": "none", "recorded_at": T0.isoformat()}
    path.write_text("\n".join(json.dumps(x) for x in [
        header,
        {"type": "tool_call", "name": "read_doc", "args": {"doc_id": MAY_NOTES}},
        {"type": "answer", "answer": answer},
    ]) + "\n")


@pytest.fixture
def cli_env(tmp_path, corpus, config):
    cfg = tmp_path / "gate_config.json"
    cfg.write_text(json.dumps(config))
    return {"tmp": tmp_path, "corpus": corpus, "cfg": cfg, "runs": tmp_path / "runs",
            "approvals": tmp_path / "approvals.jsonl", "reviews": tmp_path / "reviews.jsonl",
            "register": tmp_path / "register.jsonl", "replay": tmp_path / "replay.jsonl"}


def cli(args, **kw):
    from decisiontrace.cli import main

    out = io.StringIO()
    code = main(args, out=out, **kw)
    return code, out.getvalue()


def ask(e, question):
    return cli(["ask", question, "--model", f"replay:{e['replay']}", "--corpus", str(e["corpus"]),
                "--config", str(e["cfg"]), "--runs-dir", str(e["runs"]), "--run-id", "r1"],
               now_fn=lambda: T0)


def test_cli_apply_refuses_a_proposal_file_edited_after_approval(cli_env):
    e = cli_env
    write_replay(e["replay"], good_answer())
    ask(e, good_answer()["question"])
    proposal_path = e["runs"] / "r1" / "proposal.json"
    cli(["approve", str(proposal_path), "--approvals", str(e["approvals"]), "--reviews", str(e["reviews"]),
         "--config", str(e["cfg"])], input_fn=lambda p: "approve", now_fn=lambda: T0)
    p = json.loads(proposal_path.read_text())
    p["answer"]["decision"]["work_status"] = "done"
    proposal_path.write_text(json.dumps(p))
    code, out = cli(["apply", str(proposal_path), "--approvals", str(e["approvals"]),
                     "--register", str(e["register"]), "--corpus", str(e["corpus"]), "--config", str(e["cfg"])],
                    now_fn=lambda: T0 + timedelta(minutes=5))
    assert code == 1 and "proposal_tampered" in out and not e["register"].exists()


def test_proposal_uses_the_asked_question(cli_env):
    """R11: the model answered under different question wording."""
    e = cli_env
    answer = good_answer()
    answer["question"] = "When was the DynamoDB migration completed?"
    write_replay(e["replay"], answer)
    asked = "Where does the DynamoDB migration stand?"
    code, out = ask(e, asked)
    assert code == 0
    p = json.loads((e["runs"] / "r1" / "proposal.json").read_text())
    assert p["answer"]["question"] == asked
    assert p["display"].startswith(f"Question: {asked}\n")
    assert p["model_question"] == "When was the DynamoDB migration completed?"


def test_no_model_question_key_when_the_model_echoed_it(cli_env):
    e = cli_env
    write_replay(e["replay"], good_answer())
    ask(e, good_answer()["question"])
    p = json.loads((e["runs"] / "r1" / "proposal.json").read_text())
    assert "model_question" not in p


def test_approve_shows_the_model_question_when_it_differs(cli_env):
    e = cli_env
    answer = good_answer()
    answer["question"] = "When was the DynamoDB migration completed?"
    write_replay(e["replay"], answer)
    ask(e, "Where does the DynamoDB migration stand?")
    code, out = cli(["approve", str(e["runs"] / "r1" / "proposal.json"), "--approvals", str(e["approvals"]),
                     "--reviews", str(e["reviews"]), "--config", str(e["cfg"])],
                    input_fn=lambda p: "refuse", now_fn=lambda: T0)
    assert "When was the DynamoDB migration completed?" in out
