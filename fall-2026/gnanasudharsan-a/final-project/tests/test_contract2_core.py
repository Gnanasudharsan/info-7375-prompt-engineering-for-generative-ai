"""Contract 2 (2026-12-14), part 1: gaps found by reviewing the first implementation.

Written BEFORE the fixes exist. Each test names the finding it pins down.
"""
import json
import pathlib

import pytest

from tests.conftest import good_answer

PACKAGE = pathlib.Path(__file__).resolve().parent.parent / "decisiontrace"


def codes(result):
    return {f["code"] for f in result.failures}


def test_decision_without_ticket_is_unverifiable(corpus):
    """Review finding R1: with ticket=None the status check was skipped, so an
    overstated work_status (the F1 failure) could pass by omitting the ticket."""
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["decision"]["ticket"] = None
    a["decision"]["work_status"] = "done"
    r = verify_answer(a, corpus)
    assert not r.passed and "status_unverifiable" in codes(r)


def test_answer_with_no_decision_still_verifies_its_claims(corpus):
    """An answer that makes no status claim at all (decision=None) is allowed;
    its quotes and dates are still checked."""
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["decision"] = None
    assert verify_answer(a, corpus).passed


def test_model_error_writes_a_stop_event_and_reraises(corpus, tmp_path):
    """Change h (2026-12-14 13:28): every run ends with a stop event, even when the model fails."""
    from decisiontrace.loop import Budget, run

    def broken_model(messages):
        raise RuntimeError("model down")

    ledger = tmp_path / "ledger.jsonl"
    with pytest.raises(RuntimeError):
        run("q", broken_model, corpus, ledger_path=ledger, budget=Budget(max_steps=8, max_retries=1))
    last = json.loads(ledger.read_text().splitlines()[-1])
    assert last["event"] == "stop" and last["outcome"] == "error"
    assert "RuntimeError" in last["error"]


FORBIDDEN = ["socket", "urllib", "http.client", "requests", "smtplib", "os.remove",
             "os.unlink", ".unlink(", "shutil", "rmtree", "os.system", "eval(", "exec("]


@pytest.mark.parametrize("path", sorted(PACKAGE.glob("*.py")), ids=lambda p: p.name)
def test_no_network_send_or_delete_code_in_package(path):
    """Action-surface map, as a test: no module can open a socket, send mail, or delete."""
    source = path.read_text(encoding="utf-8")
    found = [word for word in FORBIDDEN if word in source]
    assert not found, f"{path.name} contains {found}"


def test_only_the_claude_adapter_may_start_a_process():
    """The single outbound capability is the model call in model_claude.py (action-surface map)."""
    users = sorted(p.name for p in PACKAGE.glob("*.py") if "subprocess" in p.read_text(encoding="utf-8"))
    assert users in ([], ["model_claude.py"])
