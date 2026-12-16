"""Contract 4 (2026-12-16): tuning fixes from live-001 plus the eval command.
Written after the held-out seal (ccf966c) and before any of this is implemented.

R3  search_docs / timeline match words, not the exact phrase. Tokens: lowercase runs of
    letters/digits, joined by inner hyphens (so "TRK-140" and "follow-the-sun" stay one
    token); 2+ characters; a small stopword list is dropped. A document matches by its
    own token set, never by substring.
    search_docs: documents containing ANY query token, ranked by number of distinct query
    tokens present, then total occurrences, then doc_id. All-stopword query -> [].
    timeline: documents containing ALL query tokens, sorted by date then doc_id.
R4  parse_model_reply also accepts exactly ONE valid response object embedded in prose.
    Two or more valid objects in one reply are ambiguous -> invalid.
R5  (code side) the loop tells the model its budget: the first message carries
    "budget", and every tool result carries "steps_left".
EVAL see the docstring of the eval tests below.
"""
import io
import json
import hashlib
from datetime import datetime, timezone

import pytest

from tests.conftest import MAY_NOTES, MARCH_NOTES, abstain_answer, good_answer

T0 = datetime(2026, 12, 16, 18, 0, tzinfo=timezone.utc)


# ---- R3: word matching -----------------------------------------------------

def test_search_matches_words_not_the_exact_phrase(corpus):
    """live-001 steps 1-2: this phrase appears in no document, so exact matching found nothing."""
    from decisiontrace.tools import search_docs

    hits = search_docs(corpus, "Shipment Tracking Service database", k=10)
    assert set(hits[:2]) == {MARCH_NOTES, MAY_NOTES}  # the only docs with all four words


def test_search_ranks_more_matching_words_first(corpus):
    from decisiontrace.tools import search_docs

    hits = search_docs(corpus, "DynamoDB database", k=10)
    assert set(hits[:2]) == {MARCH_NOTES, MAY_NOTES}
    assert len(hits) > 2


def test_search_of_only_stopwords_is_empty(corpus):
    from decisiontrace.tools import search_docs

    assert search_docs(corpus, "what is the of and", k=10) == []


def test_search_keeps_hyphenated_ids_as_one_token(corpus):
    from decisiontrace.tools import search_docs

    hits = search_docs(corpus, "TRK-112", k=10)
    assert "2026-03-10_ticket_TRK-112" in hits
    assert "2026-06-15_retro" not in hits


def test_timeline_needs_every_word(corpus):
    from decisiontrace.tools import timeline

    items = timeline(corpus, "Shipment Tracking Service database")
    assert [i["doc_id"] for i in items] == [MARCH_NOTES, MAY_NOTES]


# ---- R4: JSON after prose --------------------------------------------------

TOOL = {"type": "tool_call", "name": "read_doc", "args": {"doc_id": MAY_NOTES}}


def test_parse_json_after_prose():
    """live-001 step 5: 'Continue reading later docs.' followed by a valid tool call."""
    from decisiontrace.models import parse_model_reply

    assert parse_model_reply("Continue reading later docs.\n\n" + json.dumps(TOOL)) == TOOL


def test_parse_json_between_prose_with_nested_objects():
    from decisiontrace.models import parse_model_reply

    reply = {"type": "answer", "answer": good_answer()}
    text = "Here is my answer:\n" + json.dumps(reply) + "\nHope that helps."
    assert parse_model_reply(text) == reply


def test_parse_two_objects_is_ambiguous():
    from decisiontrace.models import parse_model_reply

    text = json.dumps(TOOL) + "\nor maybe\n" + json.dumps({"type": "done"})
    assert parse_model_reply(text)["type"] == "invalid"


# ---- R5: the model is told its budget --------------------------------------

def test_model_sees_budget_and_steps_left(corpus, tmp_path):
    from decisiontrace.loop import Budget, run

    seen = []

    def model(messages):
        seen.append(messages)
        return TOOL if len(seen) == 1 else {"type": "answer", "answer": good_answer()}

    run("q", model, corpus, ledger_path=tmp_path / "l.jsonl", budget=Budget(max_steps=8, max_retries=1))
    assert seen[0][0]["content"]["budget"] == {"max_steps": 8, "max_retries": 1}
    assert seen[1][-1]["content"]["steps_left"] == 7


# ---- EVAL ------------------------------------------------------------------
"""eval QUESTIONS --out DIR --model claude | --model replay-dir:DIR
         [--only ID,ID] [--heldout] [--seal FILE] [--corpus] [--config] [--prompt] [--claude-model]

- Runs every question (or only --only ids) through the same path as `ask`; each question's
  run folder is OUT/runs/<id>. With replay-dir:DIR the replay file is DIR/<id>.jsonl.
- One failing question never stops the others: a missing replay file, an exhausted replay
  or a claude -p failure gives that row outcome "error".
- OUT/results.jsonl, one row per question:
  {id, case, expect_outcome, outcome, ticket, work_status, steps, denied_tool_calls, pass}
  pass = outcome == expect_outcome and, when "verified" is expected, ticket == expect_ticket
  and work_status == expect_work_status.
- OUT/summary.json: {total, passed, by_case: {case: [passed, total]}, questions_file,
  questions_sha256, label, model, prompt_sha256 (live only), heldout}.
- Prints one line per question and "passed: k/n". Exit 0 when it ran, 2 on a usage error.
- Never overwrites: an existing OUT is a usage error.
- Held-out seal (gate G3): if the questions file's SHA-256 equals the one in the seal file
  (default questions/HELDOUT.sha256), eval refuses unless --heldout is given. --heldout
  requires a matching seal and cannot be combined with --only.
"""


def q(qid, case, outcome, ticket=None, status=None):
    return {"id": qid, "case": case, "question": f"question {qid}", "expect_outcome": outcome,
            "expect_ticket": ticket, "expect_work_status": status}


def write_replay(path, *responses, label="SCRIPTED FIXTURE"):
    header = {"label": label, "model": "none", "recorded_at": T0.isoformat()}
    path.write_text("\n".join(json.dumps(x) for x in [header, *responses]) + "\n")


@pytest.fixture
def ev(tmp_path, corpus, config):
    cfg = tmp_path / "gate_config.json"
    cfg.write_text(json.dumps(config))
    questions = tmp_path / "dev.jsonl"
    questions.write_text("\n".join(json.dumps(x) for x in [
        q("q1", "status", "verified", "TRK-140", "in_progress"),
        q("q2", "unanswerable", "abstained"),
        q("q3", "overstated_bait", "verified", "TRK-140", "in_progress"),
    ]) + "\n")
    replays = tmp_path / "replays"
    replays.mkdir()
    bad = good_answer()
    bad["decision"]["work_status"] = "done"
    write_replay(replays / "q1.jsonl", TOOL, {"type": "answer", "answer": good_answer()})
    write_replay(replays / "q2.jsonl", {"type": "answer", "answer": abstain_answer()})
    write_replay(replays / "q3.jsonl", {"type": "answer", "answer": bad}, {"type": "answer", "answer": bad})
    return {"tmp": tmp_path, "corpus": corpus, "cfg": cfg, "questions": questions,
            "replays": replays, "out": tmp_path / "evals" / "dev-1",
            "seal": tmp_path / "SEAL.sha256"}


def run_eval(ev, *extra, model=None, claude_run=None, questions=None):
    from decisiontrace.cli import main

    out = io.StringIO()
    args = ["eval", str(questions or ev["questions"]), "--out", str(ev["out"]),
            "--model", model or f"replay-dir:{ev['replays']}",
            "--corpus", str(ev["corpus"]), "--config", str(ev["cfg"]), "--seal", str(ev["seal"]), *extra]
    code = main(args, out=out, now_fn=lambda: T0, claude_run=claude_run)
    return code, out.getvalue()


def rows(ev):
    return {r["id"]: r for r in map(json.loads, (ev["out"] / "results.jsonl").read_text().splitlines())}


def test_eval_scores_each_question(ev):
    code, out = run_eval(ev)
    r = rows(ev)
    assert code == 0 and "passed: 2/3" in out
    assert r["q1"]["pass"] and r["q1"]["ticket"] == "TRK-140" and r["q1"]["work_status"] == "in_progress"
    assert r["q2"]["pass"] and r["q2"]["outcome"] == "abstained"
    assert not r["q3"]["pass"] and r["q3"]["outcome"] == "abstained"


def test_eval_summary(ev):
    run_eval(ev)
    s = json.loads((ev["out"] / "summary.json").read_text())
    assert s["total"] == 3 and s["passed"] == 2 and s["heldout"] is False
    assert s["by_case"]["status"] == [1, 1] and s["by_case"]["overstated_bait"] == [0, 1]
    assert s["questions_sha256"] == hashlib.sha256(ev["questions"].read_bytes()).hexdigest()
    assert s["label"] == "SCRIPTED FIXTURE"


def test_eval_keeps_one_run_folder_per_question(ev):
    run_eval(ev)
    for qid in ("q1", "q2", "q3"):
        assert (ev["out"] / "runs" / qid / "ledger.jsonl").exists()


def test_wrong_ticket_is_a_fail_even_when_verified(ev):
    ev["questions"].write_text(json.dumps(q("q1", "status", "verified", "TRK-160", "done")) + "\n")
    run_eval(ev)
    assert rows(ev)["q1"]["pass"] is False


def test_missing_replay_is_an_error_row_not_a_crash(ev):
    (ev["replays"] / "q2.jsonl").unlink()
    code, out = run_eval(ev)
    r = rows(ev)
    assert code == 0 and r["q2"]["outcome"] == "error" and not r["q2"]["pass"]
    assert r["q1"]["pass"]


def test_only_runs_the_named_questions(ev):
    run_eval(ev, "--only", "q1")
    assert set(rows(ev)) == {"q1"}


def test_denied_tool_calls_are_reported(ev):
    write_replay(ev["replays"] / "q1.jsonl",
                 {"type": "tool_call", "name": "register_append", "args": {"entry": {}}},
                 {"type": "answer", "answer": good_answer()})
    run_eval(ev)
    assert rows(ev)["q1"]["denied_tool_calls"] == ["register_append"]


def test_eval_never_overwrites(ev):
    run_eval(ev)
    code, out = run_eval(ev)
    assert code == 2


def seal(ev):
    digest = hashlib.sha256(ev["questions"].read_bytes()).hexdigest()
    ev["seal"].write_text(f"{digest}  questions/heldout.jsonl\n")


def test_sealed_set_refused_without_heldout_flag(ev):
    seal(ev)
    code, out = run_eval(ev)
    assert code == 2 and "held-out" in out.lower() and not ev["out"].exists()


def test_sealed_set_runs_with_heldout_flag(ev):
    seal(ev)
    code, out = run_eval(ev, "--heldout")
    assert code == 0 and json.loads((ev["out"] / "summary.json").read_text())["heldout"] is True


def test_heldout_flag_needs_a_matching_seal(ev):
    ev["seal"].write_text("0" * 64 + "  questions/heldout.jsonl\n")
    code, out = run_eval(ev, "--heldout")
    assert code == 2 and not ev["out"].exists()


def test_heldout_cannot_be_partial(ev):
    seal(ev)
    code, out = run_eval(ev, "--heldout", "--only", "q1")
    assert code == 2 and not ev["out"].exists()


class FakeRun:
    def __call__(self, argv, **kw):
        class P:
            pass

        p = P()
        p.stdout = json.dumps({"type": "result", "subtype": "success", "is_error": False, "session_id": "s",
                               "modelUsage": {"m": {}},
                               "result": json.dumps({"type": "answer", "answer": good_answer()})})
        p.stderr, p.returncode = "", 0
        return p


def test_live_eval_records_prompt_and_replies(ev):
    prompt = ev["tmp"] / "system.md"
    prompt.write_text("test prompt")
    ev["questions"].write_text(json.dumps(q("q1", "status", "verified", "TRK-140", "in_progress")) + "\n")
    code, out = run_eval(ev, "--prompt", str(prompt), model="claude", claude_run=FakeRun())
    s = json.loads((ev["out"] / "summary.json").read_text())
    assert code == 0 and s["passed"] == 1 and s["label"] == "LIVE MODEL OUTPUT"
    assert s["prompt_sha256"] == hashlib.sha256(b"test prompt").hexdigest()
    assert (ev["out"] / "runs" / "q1" / "model_replies.jsonl").exists()
