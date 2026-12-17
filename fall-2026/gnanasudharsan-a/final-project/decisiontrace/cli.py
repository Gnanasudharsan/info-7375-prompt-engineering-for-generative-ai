"""The command line: python -m decisiontrace ask | eval | approve | apply.

main(argv, input_fn=None, now_fn=None, out=None, claude_run=None) -> exit code
  0  success: ask reached 'verified', approve recorded a decision, apply wrote
  1  ask ended without 'verified', or the gate refused the register write
  2  usage or setup error (nothing is written to approvals or the register)

All times are timezone-aware UTC (review note R2); a clock that returns a
naive or non-UTC time is refused. approve refuses to run without an
interactive terminal unless input_fn is given, so a script or an agent cannot
pipe in "approve".

ask --model claude (Contract 3) reads the system prompt from --prompt FILE
(default prompts/system.md) before any run folder exists. The ledger's first
line says LIVE MODEL OUTPUT with the model name and prompt_sha256; every reply
is recorded to model_replies.jsonl (replayable offline) and the attempt records
go to claude_attempts.json whatever the outcome. claude_run is handed to
ClaudeCliModel(run=...) so tests can use a fake process. --prompt and
--claude-model are refused with a replay model.

eval (Contract 4) scores a question set. Every question goes through
_run_question, the same path ask uses; its run folder is OUT/runs/<id>. It
writes OUT/results.jsonl and OUT/summary.json, never overwrites OUT, and
exits 0 when it ran, 2 on a usage error. A question that fails (missing or
exhausted replay, claude -p failure, any other exception) becomes an "error"
row and the rest still run. Gate G3: a questions file whose SHA-256 matches
the seal runs only with --heldout, and --heldout cannot be combined with --only.

Contract 5 (audit R11): the system owns the question. ask builds the proposal
with "question" set to the question that was asked; if the model wrote a
different one it is kept as proposal["model_question"], and approve prints it
before the display. The run's ledger keeps the model's answer unchanged.
"""
import hashlib
import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .gate import DECISIONS, check_apply, make_proposal, record_decision
from .loop import Budget, run
from .model_claude import DEFAULT_MODEL, ClaudeCliError, ClaudeCliModel
from .models import RecordingModel, ReplayExhausted, ReplayModel
from .register import DuplicateEntry, GateRefused, append_entry

DEFAULT_CORPUS = "corpus"
DEFAULT_CONFIG = "gate_config.json"
DEFAULT_RUNS = "runs"
DEFAULT_APPROVALS = "approvals.jsonl"
DEFAULT_REVIEWS = "reviews.jsonl"
DEFAULT_REGISTER = "register.jsonl"
DEFAULT_PROMPT = "prompts/system.md"
DEFAULT_SEAL = "questions/HELDOUT.sha256"
LIVE_LABEL = "LIVE MODEL OUTPUT"
RECORDED_LABEL = "RECORDED MODEL OUTPUT"
PROMPT = "approve / refuse / defer: "


class UsageError(Exception):
    pass


def _utc_now():
    return datetime.now(timezone.utc)


def _checked(now):
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() != timedelta(0):
        raise UsageError(f"clock must return a timezone-aware UTC datetime, got {now!r}")
    return now


def _load_json(path, what):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise UsageError(f"{what} not found: {path}") from None
    except ValueError as e:
        raise UsageError(f"{what} is not valid JSON: {path} ({e})") from None


def _parser():
    p = argparse.ArgumentParser(prog="python -m decisiontrace")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("ask", help="run the loop on one question")
    a.add_argument("question")
    a.add_argument("--model", required=True, help="replay:PATH or claude")
    a.add_argument("--corpus", default=DEFAULT_CORPUS)
    a.add_argument("--config", default=DEFAULT_CONFIG)
    a.add_argument("--runs-dir", default=DEFAULT_RUNS)
    a.add_argument("--run-id")
    a.add_argument("--stop-file")
    a.add_argument("--prompt", help=f"system prompt file for --model claude "
                                    f"(default {DEFAULT_PROMPT})")
    a.add_argument("--claude-model", help=f"model name for --model claude "
                                          f"(default {DEFAULT_MODEL})")

    e = sub.add_parser("eval", help="score a question set through the ask path")
    e.add_argument("questions")
    e.add_argument("--out", required=True)
    e.add_argument("--model", required=True, help="replay-dir:DIR or claude")
    e.add_argument("--only", help="comma-separated question ids")
    e.add_argument("--heldout", action="store_true",
                   help="run the sealed held-out set (whole set only)")
    e.add_argument("--seal", default=DEFAULT_SEAL)
    e.add_argument("--corpus", default=DEFAULT_CORPUS)
    e.add_argument("--config", default=DEFAULT_CONFIG)
    e.add_argument("--prompt", help=f"system prompt file for --model claude "
                                    f"(default {DEFAULT_PROMPT})")
    e.add_argument("--claude-model", help=f"model name for --model claude "
                                          f"(default {DEFAULT_MODEL})")

    b = sub.add_parser("approve", help="show a proposal and record my decision")
    b.add_argument("proposal")
    b.add_argument("--approvals", default=DEFAULT_APPROVALS)
    b.add_argument("--reviews", default=DEFAULT_REVIEWS)
    b.add_argument("--config", default=DEFAULT_CONFIG)

    c = sub.add_parser("apply", help="gate check, then append to the register")
    c.add_argument("proposal")
    c.add_argument("--approvals", default=DEFAULT_APPROVALS)
    c.add_argument("--register", default=DEFAULT_REGISTER)
    c.add_argument("--corpus", default=DEFAULT_CORPUS)
    c.add_argument("--config", default=DEFAULT_CONFIG)
    return p


class _Live:
    """The prompt and model name for --model claude. A fresh adapter is built
    per run (_run_question), so each run folder gets its own attempt records."""

    def __init__(self, system_prompt, model_name, prompt_sha256, claude_run):
        self.system_prompt = system_prompt
        self.model_name = model_name
        self.prompt_sha256 = prompt_sha256
        self.claude_run = claude_run


def _make_live(args, claude_run):
    """Read the prompt file. Writes nothing."""
    prompt_path = Path(args.prompt or DEFAULT_PROMPT)
    try:
        prompt_bytes = prompt_path.read_bytes()
    except FileNotFoundError:
        raise UsageError(f"system prompt file not found: {prompt_path}") from None
    except OSError as e:
        raise UsageError(f"system prompt file unreadable: {prompt_path} ({e})") from None
    try:
        system_prompt = prompt_bytes.decode("utf-8")
    except UnicodeDecodeError as e:
        raise UsageError(f"system prompt file is not UTF-8: {prompt_path} ({e})") from None
    if not system_prompt.strip():
        raise UsageError(f"system prompt file is empty: {prompt_path}")
    return _Live(system_prompt, args.claude_model or DEFAULT_MODEL,
                 hashlib.sha256(prompt_bytes).hexdigest(), claude_run)


def _make_model(path):
    """(model, label, model_name, recorded_at) for a replay file."""
    try:
        m = ReplayModel(path)
    except FileNotFoundError:
        raise UsageError(f"replay file not found: {path}") from None
    except ValueError as e:
        raise UsageError(f"bad replay file {path}: {e}") from None
    return m, m.label, m.model, m.recorded_at


def _run_question(question, run_dir, corpus, budget, now, say,
                  replay_path=None, live=None, stop_file=None):
    """The one path from a question to a run folder; ask and eval both use it.

    Raises UsageError before anything is written (bad replay file, run folder
    exists). Otherwise returns {outcome, result, ledger, label, model, error},
    where outcome is "error" (and error says why) for an exhausted replay or a
    claude -p failure.
    """
    inner = None
    if live is None:
        model, label, model_name, recorded_at = _make_model(replay_path)
    else:
        inner = ClaudeCliModel(live.system_prompt, run=live.claude_run, model=live.model_name)
    run_dir = Path(run_dir)
    if run_dir.exists():
        raise UsageError(f"run id already used: {run_dir}")
    run_dir.mkdir(parents=True)
    ledger = run_dir / "ledger.jsonl"
    first = {"event": "model"}
    if live is not None:
        label, model_name, recorded_at = LIVE_LABEL, live.model_name, now.isoformat()
        first["prompt_sha256"] = live.prompt_sha256
        model = RecordingModel(inner, run_dir / "model_replies.jsonl",
                               {"label": RECORDED_LABEL, "model": model_name,
                                "recorded_at": recorded_at,
                                "prompt_sha256": live.prompt_sha256})
    first.update(label=label, model=model_name, recorded_at=recorded_at)
    with open(ledger, "x", encoding="utf-8") as f:
        f.write(json.dumps(first, sort_keys=True) + "\n")

    shown = f"model: {label} ({model_name}, recorded {recorded_at}"
    if live is not None:
        shown += f", prompt_sha256 {live.prompt_sha256}"
    say(shown + ")")
    done = {"result": None, "ledger": ledger, "label": label, "model": model_name, "error": None}
    try:
        result = run(question, model, corpus, ledger_path=ledger, budget=budget,
                     stop_file=stop_file)
    except ReplayExhausted as e:
        return {**done, "outcome": "error", "error": f"replay exhausted: {e}"}
    except ClaudeCliError as e:
        return {**done, "outcome": "error", "error": f"claude -p failed: {e}"}
    finally:
        if inner is not None:
            attempts = run_dir / "claude_attempts.json"
            with open(attempts, "x", encoding="utf-8") as f:
                f.write(json.dumps(inner.attempts, indent=2, sort_keys=True) + "\n")
    return {**done, "outcome": result.outcome, "result": result}


def _ask(args, now_fn, say, claude_run=None):
    live = replay_path = None
    if args.model == "claude":
        live = _make_live(args, claude_run)
    else:
        if args.prompt is not None or args.claude_model is not None:
            raise UsageError("--prompt and --claude-model apply only to --model claude")
        if not args.model.startswith("replay:"):
            raise UsageError(f"--model must be replay:PATH or claude, not {args.model!r}")
        replay_path = args.model[len("replay:"):]
    config = _load_json(args.config, "config")
    budget = Budget(**config["budget"])
    now = _checked(now_fn())
    run_id = args.run_id or now.strftime("%Y%m%dT%H%M%SZ")
    r = _run_question(args.question, Path(args.runs_dir) / run_id, args.corpus, budget, now, say,
                      replay_path=replay_path, live=live, stop_file=args.stop_file)
    if r["error"] is not None:
        say(f"outcome: error ({r['error']})")
        say(f"ledger: {r['ledger']}")
        return 2
    say(f"outcome: {r['outcome']}")
    say(f"ledger: {r['ledger']}")
    if r["outcome"] != "verified":
        return 1
    answer = json.loads(json.dumps(r["result"].answer))
    model_q = answer["question"]
    answer["question"] = args.question
    proposal = make_proposal(answer, args.corpus, config)
    if model_q != args.question:
        proposal["model_question"] = model_q
    proposal_path = r["ledger"].parent / "proposal.json"
    with open(proposal_path, "x", encoding="utf-8") as f:
        f.write(json.dumps(proposal, indent=2, sort_keys=True) + "\n")
    say(f"proposal: {proposal_path}")
    return 0


_QUESTION_ID = re.compile(r"[A-Za-z0-9_-]+")
_QUESTION_KEYS = ("id", "case", "question", "expect_outcome")


def _load_questions(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise UsageError(f"questions file not found: {path}") from None
    questions, seen = [], set()
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError as e:
            raise UsageError(f"questions line {n} is not JSON: {e}") from None
        if not isinstance(item, dict) or any(k not in item for k in _QUESTION_KEYS):
            raise UsageError(f"questions line {n} needs {', '.join(_QUESTION_KEYS)}")
        qid = item["id"]
        if not isinstance(qid, str) or not _QUESTION_ID.fullmatch(qid):
            raise UsageError(f"questions line {n}: id must match [A-Za-z0-9_-]+, got {qid!r}")
        if qid in seen:
            raise UsageError(f"questions line {n}: duplicate id {qid!r}")
        seen.add(qid)
        questions.append(item)
    if not questions:
        raise UsageError(f"questions file is empty: {path}")
    return questions


def _read_seal(path):
    """The digest in the seal file (its first word), or None if there is no seal file."""
    try:
        words = Path(path).read_text(encoding="utf-8").split()
    except FileNotFoundError:
        return None
    return words[0].lower() if words else None


def _ledger_facts(ledger):
    """(steps from the stop event, names of denied tool calls) read from a run's ledger."""
    steps, denied = None, []
    try:
        lines = Path(ledger).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return steps, denied
    for line in lines:
        entry = json.loads(line)
        if entry.get("event") == "stop":
            steps = entry.get("steps")
        elif str(entry.get("action", "")).startswith("tool:") and not entry["result"].get("allowed"):
            denied.append(entry["action"][len("tool:"):])
    return steps, denied


def _one_or_sorted(values):
    values = sorted(set(v for v in values if v is not None))
    if not values:
        return None
    return values[0] if len(values) == 1 else values


def _evaluate(args, now_fn, say, claude_run=None):
    live = replay_dir = None
    if args.model == "claude":
        live = _make_live(args, claude_run)
    else:
        if args.prompt is not None or args.claude_model is not None:
            raise UsageError("--prompt and --claude-model apply only to --model claude")
        if not args.model.startswith("replay-dir:"):
            raise UsageError(f"--model must be replay-dir:DIR or claude, not {args.model!r}")
        replay_dir = Path(args.model[len("replay-dir:"):])

    out_dir = Path(args.out)
    if out_dir.exists():
        raise UsageError(f"output folder already exists (eval never overwrites): {out_dir}")
    qbytes = _read_bytes(args.questions)
    digest = hashlib.sha256(qbytes).hexdigest()
    questions = _load_questions(args.questions)
    sealed = _read_seal(args.seal)
    if args.heldout:
        if args.only:
            raise UsageError("--heldout runs the whole held-out set; it cannot be combined with --only")
        if sealed != digest:
            raise UsageError(f"--heldout needs a seal matching this questions file "
                             f"(seal {args.seal}: {sealed}, file: {digest})")
    elif sealed == digest:
        raise UsageError(f"{args.questions} is the sealed held-out set (gate G3); "
                         f"it runs only with --heldout, once, after the system is frozen")
    if args.only:
        wanted = [x.strip() for x in args.only.split(",") if x.strip()]
        known = {q["id"] for q in questions}
        unknown = [x for x in wanted if x not in known]
        if unknown or not wanted:
            raise UsageError(f"--only names unknown ids: {', '.join(unknown) or '(none)'}")
        questions = [q for q in questions if q["id"] in set(wanted)]
    config = _load_json(args.config, "config")
    budget = Budget(**config["budget"])
    now = _checked(now_fn())

    out_dir.mkdir(parents=True)
    quiet = lambda text: None  # noqa: E731  (eval prints one line per question)
    rows, labels, models = [], [], []
    with open(out_dir / "results.jsonl", "x", encoding="utf-8") as results:
        for q in questions:
            qid = q["id"]
            run_dir = out_dir / "runs" / qid
            error = None
            try:
                r = _run_question(q["question"], run_dir, args.corpus, budget, now, quiet,
                                  replay_path=None if live else replay_dir / f"{qid}.jsonl",
                                  live=live)
                labels.append(r["label"])
                models.append(r["model"])
                error = r["error"]
            except Exception as e:  # one failing question never stops the others
                r = {"outcome": "error", "result": None, "ledger": run_dir / "ledger.jsonl"}
                error = f"{type(e).__name__}: {e}"
            result = r["result"]
            steps, denied = _ledger_facts(r["ledger"])
            if result is not None:
                steps = result.steps
            decision = (result.answer or {}).get("decision") if result is not None else None
            decision = decision if isinstance(decision, dict) else {}
            verified = r["outcome"] == "verified"
            row = {
                "id": qid,
                "case": q["case"],
                "expect_outcome": q["expect_outcome"],
                "outcome": r["outcome"],
                "ticket": decision.get("ticket") if verified else None,
                "work_status": decision.get("work_status") if verified else None,
                "steps": steps,
                "denied_tool_calls": denied,
            }
            row["pass"] = row["outcome"] == q["expect_outcome"] and (
                q["expect_outcome"] != "verified"
                or (row["ticket"] == q.get("expect_ticket")
                    and row["work_status"] == q.get("expect_work_status")))
            if error is not None:
                row["error"] = error
            results.write(json.dumps(row, sort_keys=True) + "\n")
            results.flush()
            rows.append(row)
            say(f"{qid}  {q['case']}  {row['outcome']} (expected {q['expect_outcome']})  "
                f"{'PASS' if row['pass'] else 'FAIL'}" + (f"  [{error}]" if error else ""))

    by_case = {}
    for row in rows:
        tally = by_case.setdefault(row["case"], [0, 0])
        tally[0] += row["pass"]
        tally[1] += 1
    passed = sum(row["pass"] for row in rows)
    summary = {
        "total": len(rows),
        "passed": passed,
        "by_case": by_case,
        "questions_file": str(args.questions),
        "questions_sha256": digest,
        "label": LIVE_LABEL if live else _one_or_sorted(labels),
        "model": live.model_name if live else _one_or_sorted(models),
        "heldout": bool(args.heldout),
    }
    if live is not None:
        summary["prompt_sha256"] = live.prompt_sha256
    with open(out_dir / "summary.json", "x", encoding="utf-8") as f:
        f.write(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    say(f"passed: {passed}/{len(rows)}")
    say(f"results: {out_dir / 'results.jsonl'}")
    return 0


def _read_bytes(path):
    try:
        return Path(path).read_bytes()
    except FileNotFoundError:
        raise UsageError(f"questions file not found: {path}") from None


def _approve(args, input_fn, now_fn, say):
    if input_fn is None:
        if not sys.stdin.isatty():
            raise UsageError("approve needs an interactive terminal; "
                             "it will not read a decision from a pipe or a script")
        input_fn = input
    proposal = _load_json(args.proposal, "proposal")
    config = _load_json(args.config, "config")
    approver = config.get("approver")
    display = proposal["display"]

    if "model_question" in proposal:
        say(f'Note: the model answered under different wording: "{proposal["model_question"]}"')
    say(display)
    shown_at = _checked(now_fn())
    word = input_fn(PROMPT).strip().lower()
    answered_at = _checked(now_fn())
    if word not in DECISIONS:
        raise UsageError(f"decision must be one of {', '.join(DECISIONS)}; nothing recorded")

    rec = record_decision(proposal, approver, word, display, answered_at, args.approvals)
    review = {
        "proposal_id": proposal["proposal_id"],
        "fingerprint": rec["fingerprint"],
        "approver": approver,
        "decision": word,
        "shown_at": shown_at.isoformat(),
        "answered_at": answered_at.isoformat(),
        "review_seconds": (answered_at - shown_at).total_seconds(),
    }
    reviews = Path(args.reviews)
    reviews.parent.mkdir(parents=True, exist_ok=True)
    with open(reviews, "a", encoding="utf-8") as f:
        f.write(json.dumps(review, sort_keys=True) + "\n")
    say(f"recorded: {word} by {approver} at {rec['at']} "
        f"(review {review['review_seconds']:g}s)")
    return 0


def _apply(args, now_fn, say):
    proposal = _load_json(args.proposal, "proposal")
    config = _load_json(args.config, "config")
    gate = check_apply(proposal, args.approvals, args.corpus, config, _checked(now_fn()))
    if not gate.allowed:
        say(f"refused: {', '.join(gate.reasons)}")
        return 1
    try:
        entry = append_entry(args.register, proposal, gate)
    except DuplicateEntry:
        say("refused: duplicate entry (this proposal is already in the register)")
        return 1
    except GateRefused as e:
        say(f"refused: {e}")
        return 1
    say(f"written: {entry['proposal_id']} to {args.register}")
    return 0


def main(argv=None, input_fn=None, now_fn=None, out=None, claude_run=None):
    out = out or sys.stdout
    now_fn = now_fn or _utc_now

    def say(text):
        print(text, file=out)

    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:
        return 0 if e.code == 0 else 2
    try:
        if args.command == "ask":
            return _ask(args, now_fn, say, claude_run)
        if args.command == "eval":
            return _evaluate(args, now_fn, say, claude_run)
        if args.command == "approve":
            return _approve(args, input_fn, now_fn, say)
        return _apply(args, now_fn, say)
    except UsageError as e:
        say(f"error: {e}")
        return 2
