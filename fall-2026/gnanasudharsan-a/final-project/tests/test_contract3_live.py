"""Contract 3 (2026-12-14): `ask --model claude`, the live path.

main(argv, input_fn=None, now_fn=None, out=None, claude_run=None)
  claude_run is passed to ClaudeCliModel(run=...) so tests use a fake process.

ask --model claude [--prompt FILE] [--claude-model NAME]
  - The system prompt comes from FILE (default prompts/system.md). Missing → exit 2,
    and no run folder is created.
  - The ledger's first line records label "LIVE MODEL OUTPUT", the model name, and
    prompt_sha256, so every run says which prompt version produced it.
  - Every live reply is saved by RecordingModel to RUNS/ID/model_replies.jsonl
    (header label "RECORDED MODEL OUTPUT"), so the run can be replayed offline.
  - The attempt records (no prompt text) are saved to RUNS/ID/claude_attempts.json
    whatever the outcome, including errors.
  - A ClaudeCliError is not a crash: "outcome: error", exit 2, ledger ends with a
    stop event whose outcome is "error".
"""
import hashlib
import io
import json
from datetime import datetime, timezone

import pytest

from tests.conftest import MAY_NOTES, good_answer

T0 = datetime(2026, 12, 14, 19, 0, tzinfo=timezone.utc)
PROMPT_TEXT = "You answer from the Northwind corpus only. (test prompt)"


def envelope(result, is_error=False):
    return json.dumps({"type": "result", "subtype": "success", "is_error": is_error,
                       "result": result, "session_id": "s", "modelUsage": {"claude-test-model": {}}})


class FakeRun:
    """Returns the given replies in order, one per `claude -p` call."""

    def __init__(self, *replies, returncode=0):
        self.replies, self.returncode, self.calls = list(replies), returncode, []

    def __call__(self, argv, **kw):
        self.calls.append((argv, kw))
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]

        class P:
            pass

        p = P()
        p.stdout, p.stderr, p.returncode = reply, "", self.returncode
        return p


GOOD_RUN = (
    envelope(json.dumps({"type": "tool_call", "name": "read_doc", "args": {"doc_id": MAY_NOTES}})),
    envelope(json.dumps({"type": "answer", "answer": good_answer()})),
)


@pytest.fixture
def env(tmp_path, corpus, config):
    cfg = tmp_path / "gate_config.json"
    cfg.write_text(json.dumps(config))
    prompt = tmp_path / "system.md"
    prompt.write_text(PROMPT_TEXT)
    return {"corpus": corpus, "cfg": cfg, "prompt": prompt, "runs": tmp_path / "runs"}


def ask_live(env, fake, run_id="live1", extra=()):
    from decisiontrace.cli import main

    out = io.StringIO()
    code = main(["ask", "Which database?", "--model", "claude", "--prompt", str(env["prompt"]),
                 "--corpus", str(env["corpus"]), "--config", str(env["cfg"]),
                 "--runs-dir", str(env["runs"]), "--run-id", run_id, *extra],
                out=out, now_fn=lambda: T0, claude_run=fake)
    return code, out.getvalue()


def lines(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def test_live_ask_reaches_verified_and_says_it_is_live(env):
    code, out = ask_live(env, FakeRun(*GOOD_RUN))
    assert code == 0 and "outcome: verified" in out and "LIVE MODEL OUTPUT" in out


def test_live_ask_sends_the_prompt_file_as_the_system_prompt(env):
    fake = FakeRun(*GOOD_RUN)
    ask_live(env, fake)
    argv, kw = fake.calls[0]
    assert argv[argv.index("--system-prompt") + 1] == PROMPT_TEXT


def test_ledger_records_label_model_and_prompt_hash(env):
    ask_live(env, FakeRun(*GOOD_RUN))
    first = lines(env["runs"] / "live1" / "ledger.jsonl")[0]
    assert first["label"] == "LIVE MODEL OUTPUT"
    assert first["prompt_sha256"] == hashlib.sha256(PROMPT_TEXT.encode("utf-8")).hexdigest()
    assert first["model"]


def test_claude_model_name_can_be_chosen(env):
    fake = FakeRun(*GOOD_RUN)
    ask_live(env, fake, extra=("--claude-model", "claude-sonnet-test"))
    argv, kw = fake.calls[0]
    assert argv[argv.index("--model") + 1] == "claude-sonnet-test"


def test_every_live_reply_is_recorded_and_replayable(env):
    from decisiontrace.cli import main

    ask_live(env, FakeRun(*GOOD_RUN))
    rec = env["runs"] / "live1" / "model_replies.jsonl"
    assert lines(rec)[0]["label"] == "RECORDED MODEL OUTPUT"
    assert len(lines(rec)) == 1 + 2  # header + two replies
    out = io.StringIO()
    code = main(["ask", "Which database?", "--model", f"replay:{rec}",
                 "--corpus", str(env["corpus"]), "--config", str(env["cfg"]),
                 "--runs-dir", str(env["runs"]), "--run-id", "replay1"], out=out, now_fn=lambda: T0)
    assert code == 0 and "outcome: verified" in out.getvalue()
    assert "RECORDED MODEL OUTPUT" in out.getvalue()


def test_attempts_are_saved_without_the_prompt_text(env):
    ask_live(env, FakeRun(*GOOD_RUN))
    saved = (env["runs"] / "live1" / "claude_attempts.json").read_text()
    attempts = json.loads(saved)
    assert len(attempts) == 2 and PROMPT_TEXT not in saved


def test_missing_prompt_file_is_a_setup_error_with_no_run_folder(env):
    env["prompt"].unlink()
    code, out = ask_live(env, FakeRun(*GOOD_RUN))
    assert code == 2 and "prompt" in out.lower()
    assert not (env["runs"] / "live1").exists()


def test_claude_failure_is_recorded_not_crashed(env):
    code, out = ask_live(env, FakeRun(envelope("x", is_error=True)))
    assert code == 2 and "outcome: error" in out
    assert lines(env["runs"] / "live1" / "ledger.jsonl")[-1]["outcome"] == "error"
    assert (env["runs"] / "live1" / "claude_attempts.json").exists()


def test_unparseable_live_reply_is_handled_by_the_loop(env):
    """A reply that isn't one JSON object is 'invalid' (logged, counts as a step), not a crash."""
    code, out = ask_live(env, FakeRun(envelope("Sure! Here is my answer in prose.")))
    assert code == 1 and "outcome: budget_exhausted" in out
