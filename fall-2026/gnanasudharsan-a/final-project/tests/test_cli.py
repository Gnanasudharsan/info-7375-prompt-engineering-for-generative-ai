"""Contract 2 (2026-12-14), part 3: the command line, `python -m decisiontrace`.

main(argv, input_fn=None, now_fn=None, out=None) -> int exit code.
  ask QUESTION --model replay:PATH|claude [--corpus DIR] [--config FILE]
               [--runs-dir DIR] [--run-id ID] [--stop-file FILE]
      Writes RUNS/ID/ledger.jsonl, and RUNS/ID/proposal.json only if verified.
      Prints "outcome: <outcome>" and, for replays, "model: <label>".
  approve PROPOSAL [--approvals FILE] [--reviews FILE] [--config FILE]
      Prints the proposal's display, then asks "approve / refuse / defer: ".
      Refuses to run without an interactive terminal unless input_fn is given,
      so a script or an agent cannot pipe in "approve".
      Records review_seconds (time from display to answer) in the reviews file.
  apply PROPOSAL [--approvals FILE] [--register FILE] [--corpus DIR] [--config FILE]
      check_apply then append_entry. Exit 0 = written; 1 = refused (reasons printed).
All times are timezone-aware UTC (review note R2).
"""
import io
import json
from datetime import datetime, timedelta, timezone

import pytest

from tests.conftest import EMAIL, MAY_NOTES, good_answer

T0 = datetime(2026, 12, 14, 18, 0, tzinfo=timezone.utc)


class Clock:
    def __init__(self, *times):
        self.times = list(times)

    def __call__(self):
        return self.times.pop(0) if len(self.times) > 1 else self.times[0]


@pytest.fixture
def env(tmp_path, corpus, config):
    cfg = tmp_path / "gate_config.json"
    cfg.write_text(json.dumps(config))
    replay = tmp_path / "replay.jsonl"
    header = {"label": "SCRIPTED FIXTURE", "model": "none", "recorded_at": T0.isoformat()}
    replay.write_text("\n".join(json.dumps(x) for x in [
        header,
        {"type": "tool_call", "name": "read_doc", "args": {"doc_id": MAY_NOTES}},
        {"type": "answer", "answer": good_answer()},
    ]) + "\n")
    return {
        "corpus": corpus, "cfg": cfg, "replay": replay, "runs": tmp_path / "runs",
        "approvals": tmp_path / "approvals.jsonl", "reviews": tmp_path / "reviews.jsonl",
        "register": tmp_path / "register.jsonl", "stop": tmp_path / "STOP",
    }


def cli(args, **kw):
    from decisiontrace.cli import main

    out = io.StringIO()
    code = main(args, out=out, **kw)
    return code, out.getvalue()


def ask(env, run_id="r1"):
    return cli(["ask", "Which database?", "--model", f"replay:{env['replay']}",
                "--corpus", str(env["corpus"]), "--config", str(env["cfg"]),
                "--runs-dir", str(env["runs"]), "--run-id", run_id,
                "--stop-file", str(env["stop"])])


def approve(env, word, clock=None):
    return cli(["approve", str(env["runs"] / "r1" / "proposal.json"),
                "--approvals", str(env["approvals"]), "--reviews", str(env["reviews"]),
                "--config", str(env["cfg"])],
               input_fn=lambda prompt: word, now_fn=clock or Clock(T0))


def apply_(env, clock=None):
    return cli(["apply", str(env["runs"] / "r1" / "proposal.json"),
                "--approvals", str(env["approvals"]), "--register", str(env["register"]),
                "--corpus", str(env["corpus"]), "--config", str(env["cfg"])],
               now_fn=clock or Clock(T0 + timedelta(minutes=5)))


def test_ask_writes_ledger_and_proposal_and_labels_the_model(env):
    code, out = ask(env)
    assert code == 0
    assert "outcome: verified" in out and "SCRIPTED FIXTURE" in out
    assert (env["runs"] / "r1" / "ledger.jsonl").exists()
    assert (env["runs"] / "r1" / "proposal.json").exists()


def test_ask_writes_no_proposal_when_not_verified(env):
    bad = good_answer()
    bad["decision"]["work_status"] = "done"
    header = {"label": "TRIGGERED ON PURPOSE", "model": "none", "recorded_at": T0.isoformat()}
    env["replay"].write_text("\n".join(json.dumps(x) for x in [
        header, {"type": "answer", "answer": bad}, {"type": "answer", "answer": bad}]) + "\n")
    code, out = ask(env)
    assert "outcome: abstained" in out and "TRIGGERED ON PURPOSE" in out
    assert not (env["runs"] / "r1" / "proposal.json").exists()


def test_ask_refuses_to_reuse_a_run_id(env):
    ask(env)
    code, out = ask(env)
    assert code != 0


def test_ask_respects_the_stop_file(env):
    env["stop"].write_text("paused")
    code, out = ask(env)
    assert "outcome: stopped" in out


def test_approve_shows_the_display_and_records_the_fingerprint(env):
    from decisiontrace.gate import fingerprint

    ask(env)
    proposal = json.loads((env["runs"] / "r1" / "proposal.json").read_text())
    code, out = approve(env, "approve")
    assert code == 0 and proposal["display"] in out
    rec = json.loads(env["approvals"].read_text().splitlines()[-1])
    assert rec["decision"] == "approve" and rec["fingerprint"] == fingerprint(proposal)


def test_approve_records_review_time(env):
    ask(env)
    approve(env, "approve", clock=Clock(T0, T0 + timedelta(seconds=95)))
    review = json.loads(env["reviews"].read_text().splitlines()[-1])
    assert review["review_seconds"] == 95


def test_approve_rejects_an_unknown_word_without_recording(env):
    ask(env)
    code, out = approve(env, "yes please")
    assert code != 0 and not env["approvals"].exists()


def test_approve_needs_an_interactive_terminal(env):
    """Without input_fn, approve reads the real stdin; under pytest that is not a TTY."""
    from decisiontrace.cli import main

    ask(env)
    out = io.StringIO()
    code = main(["approve", str(env["runs"] / "r1" / "proposal.json"),
                 "--approvals", str(env["approvals"]), "--config", str(env["cfg"])], out=out)
    assert code != 0 and not env["approvals"].exists()
    assert "interactive" in out.getvalue()


def test_apply_without_approval_is_refused(env):
    ask(env)
    code, out = apply_(env)
    assert code == 1 and "no_decision" in out and not env["register"].exists()


def test_approve_then_apply_writes_one_entry(env):
    ask(env)
    approve(env, "approve")
    code, out = apply_(env)
    assert code == 0
    assert len(env["register"].read_text().splitlines()) == 1


def test_apply_after_a_source_edit_is_refused(env):
    ask(env)
    approve(env, "approve")
    with open(env["corpus"] / f"{EMAIL}.txt", "a") as f:
        f.write("\nedited after approval\n")
    code, out = apply_(env)
    assert code == 1 and "source_changed" in out and not env["register"].exists()


def test_apply_twice_is_refused(env):
    ask(env)
    approve(env, "approve")
    apply_(env)
    code, out = apply_(env)
    assert code == 1 and "duplicate" in out.lower()
    assert len(env["register"].read_text().splitlines()) == 1


def test_apply_after_expiry_is_refused(env):
    ask(env)
    approve(env, "approve")
    code, out = apply_(env, clock=Clock(T0 + timedelta(hours=25)))
    assert code == 1 and "expired" in out
