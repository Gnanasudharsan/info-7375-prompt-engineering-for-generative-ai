"""Contract 2 (2026-12-14), part 2: the models the loop can be given.

- ReplayModel: recorded responses, replayed in order. The file's first line is a
  header whose 'label' says what the responses are, so a replay is never shown as
  a live model.
- RecordingModel: wraps a live model and saves every response (never overwrites).
- parse_model_reply: turns the model's text into one loop response, or 'invalid'.
- ClaudeCliModel: one fresh `claude -p` process per call. Tests inject a fake
  `run`, so no test starts a process or uses the network.
"""
import json

import pytest

from tests.conftest import MAY_NOTES, good_answer

LABELS = ("RECORDED MODEL OUTPUT", "TRIGGERED ON PURPOSE", "SCRIPTED FIXTURE")


def write_replay(path, responses, label="RECORDED MODEL OUTPUT"):
    header = {"label": label, "model": "claude-test", "recorded_at": "2026-12-14T18:00:00+00:00"}
    path.write_text("\n".join(json.dumps(x) for x in [header, *responses]) + "\n")
    return path


# ---- ReplayModel ----------------------------------------------------------

def test_replay_returns_responses_in_order(tmp_path):
    from decisiontrace.models import ReplayModel

    p = write_replay(tmp_path / "r.jsonl", [{"type": "done"}, {"type": "answer", "answer": {}}])
    m = ReplayModel(p)
    assert m([])["type"] == "done"
    assert m([])["type"] == "answer"


def test_replay_exposes_its_label(tmp_path):
    from decisiontrace.models import ReplayModel

    p = write_replay(tmp_path / "r.jsonl", [{"type": "done"}], label="TRIGGERED ON PURPOSE")
    assert ReplayModel(p).label == "TRIGGERED ON PURPOSE"


@pytest.mark.parametrize("header", [{}, {"label": "live"}, {"label": "RECORDED MODEL OUTPUT"}])
def test_replay_rejects_a_missing_or_unknown_header(tmp_path, header):
    """The header needs a known label plus model and recorded_at."""
    from decisiontrace.models import ReplayModel

    p = tmp_path / "r.jsonl"
    p.write_text(json.dumps(header) + "\n" + json.dumps({"type": "done"}) + "\n")
    with pytest.raises(ValueError):
        ReplayModel(p)


def test_replay_exhausted_raises(tmp_path):
    from decisiontrace.models import ReplayExhausted, ReplayModel

    m = ReplayModel(write_replay(tmp_path / "r.jsonl", [{"type": "done"}]))
    m([])
    with pytest.raises(ReplayExhausted):
        m([])


def test_loop_with_replay_reaches_verified(corpus, tmp_path):
    from decisiontrace.loop import Budget, run
    from decisiontrace.models import ReplayModel

    p = write_replay(tmp_path / "r.jsonl", [
        {"type": "tool_call", "name": "read_doc", "args": {"doc_id": MAY_NOTES}},
        {"type": "answer", "answer": good_answer()},
    ])
    r = run("q", ReplayModel(p), corpus, ledger_path=tmp_path / "l.jsonl",
            budget=Budget(max_steps=8, max_retries=1))
    assert r.outcome == "verified"


# ---- RecordingModel -------------------------------------------------------

def test_recording_saves_header_and_every_response(tmp_path):
    from decisiontrace.models import RecordingModel, ReplayModel

    replies = iter([{"type": "done"}, {"type": "answer", "answer": {}}])
    header = {"label": "RECORDED MODEL OUTPUT", "model": "claude-test",
              "recorded_at": "2026-12-14T18:00:00+00:00"}
    rec = RecordingModel(lambda messages: next(replies), tmp_path / "rec.jsonl", header)
    rec([])
    rec([])
    again = ReplayModel(tmp_path / "rec.jsonl")  # a recording is a valid replay file
    assert again([])["type"] == "done" and again([])["type"] == "answer"


def test_recording_never_overwrites(tmp_path):
    from decisiontrace.models import RecordingModel

    p = tmp_path / "rec.jsonl"
    p.write_text("existing\n")
    header = {"label": "RECORDED MODEL OUTPUT", "model": "m", "recorded_at": "t"}
    with pytest.raises(FileExistsError):
        RecordingModel(lambda m: {"type": "done"}, p, header)
    assert p.read_text() == "existing\n"


# ---- parse_model_reply ----------------------------------------------------

def test_parse_plain_json():
    from decisiontrace.models import parse_model_reply

    assert parse_model_reply('{"type": "done"}') == {"type": "done"}


def test_parse_fenced_json():
    from decisiontrace.models import parse_model_reply

    text = 'Here you go:\n```json\n{"type": "tool_call", "name": "read_doc", "args": {"doc_id": "x"}}\n```'
    assert parse_model_reply(text)["name"] == "read_doc"


@pytest.mark.parametrize("text", ["not json", '{"type": "explode"}', "[1, 2]", ""])
def test_parse_garbage_is_invalid_not_an_exception(text):
    from decisiontrace.models import parse_model_reply

    out = parse_model_reply(text)
    assert out["type"] == "invalid" and out["raw"] == text


# ---- ClaudeCliModel (fake run, no process) --------------------------------

class FakeRun:
    def __init__(self, stdout, returncode=0):
        self.stdout, self.returncode, self.calls = stdout, returncode, []

    def __call__(self, argv, **kw):
        self.calls.append((argv, kw))

        class P:
            pass

        p = P()
        p.stdout, p.stderr, p.returncode = self.stdout, "", self.returncode
        return p


def envelope(result, is_error=False):
    return json.dumps({"type": "result", "subtype": "success", "is_error": is_error,
                       "result": result, "session_id": "s-1",
                       "modelUsage": {"claude-test-model": {}}})


def test_cli_model_runs_claude_print_mode_with_tools_disabled():
    from decisiontrace.model_claude import ClaudeCliModel

    fake = FakeRun(envelope('{"type": "done"}'))
    ClaudeCliModel("SYSTEM PROMPT", run=fake)([{"role": "user", "content": "q"}])
    argv, kw = fake.calls[0]
    assert argv[0] == "claude" and "-p" in argv
    assert argv[argv.index("--output-format") + 1] == "json"
    assert argv[argv.index("--tools") + 1] == ""
    assert "shell" not in kw or kw["shell"] is False


def test_cli_model_sends_messages_on_stdin_not_argv():
    from decisiontrace.model_claude import ClaudeCliModel

    fake = FakeRun(envelope('{"type": "done"}'))
    ClaudeCliModel("SYSTEM PROMPT", run=fake)([{"role": "user", "content": "SECRET-QUESTION"}])
    argv, kw = fake.calls[0]
    assert "SECRET-QUESTION" not in " ".join(argv)
    assert "SECRET-QUESTION" in kw["input"]


def test_cli_model_returns_the_parsed_reply():
    from decisiontrace.model_claude import ClaudeCliModel

    reply = ClaudeCliModel("S", run=FakeRun(envelope('{"type": "done"}')))([])
    assert reply == {"type": "done"}


def test_cli_model_records_each_attempt_without_the_prompt_text():
    from decisiontrace.model_claude import ClaudeCliModel

    m = ClaudeCliModel("VERY LONG SYSTEM PROMPT", run=FakeRun(envelope('{"type": "done"}')))
    m([])
    a = m.attempts[0]
    assert "VERY LONG SYSTEM PROMPT" not in json.dumps(a["command"])
    assert a["returncode"] == 0 and a["raw_text"] == '{"type": "done"}'
    assert "claude-test-model" in a["reported_models"]


@pytest.mark.parametrize("fake", [
    FakeRun(envelope('{"type": "done"}'), returncode=1),
    FakeRun(envelope("x", is_error=True)),
    FakeRun("not an envelope"),
])
def test_cli_model_failures_raise(fake):
    from decisiontrace.model_claude import ClaudeCliError, ClaudeCliModel

    with pytest.raises(ClaudeCliError):
        ClaudeCliModel("S", run=fake)([])
