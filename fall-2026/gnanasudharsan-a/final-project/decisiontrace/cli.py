"""The command line: python -m decisiontrace ask | approve | apply.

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
"""
import hashlib
import argparse
import json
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
    """What the live path needs before and after the run folder exists."""

    def __init__(self, inner, model_name, prompt_sha256):
        self.inner = inner
        self.model_name = model_name
        self.prompt_sha256 = prompt_sha256


def _make_live(args, claude_run):
    """Read the prompt file and build the Claude adapter. Writes nothing."""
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
    model_name = args.claude_model or DEFAULT_MODEL
    inner = ClaudeCliModel(system_prompt, run=claude_run, model=model_name)
    return _Live(inner, model_name, hashlib.sha256(prompt_bytes).hexdigest())


def _make_model(spec):
    """(model, label, model_name, recorded_at) for --model replay:PATH."""
    if spec.startswith("replay:"):
        path = spec[len("replay:"):]
        try:
            m = ReplayModel(path)
        except FileNotFoundError:
            raise UsageError(f"replay file not found: {path}") from None
        except ValueError as e:
            raise UsageError(f"bad replay file {path}: {e}") from None
        return m, m.label, m.model, m.recorded_at
    raise UsageError(f"--model must be replay:PATH or claude, not {spec!r}")


def _ask(args, now_fn, say, claude_run=None):
    live = None
    if args.model == "claude":
        live = _make_live(args, claude_run)
    else:
        if args.prompt is not None or args.claude_model is not None:
            raise UsageError("--prompt and --claude-model apply only to --model claude")
        model, label, model_name, recorded_at = _make_model(args.model)
    config = _load_json(args.config, "config")
    budget = Budget(**config["budget"])
    now = _checked(now_fn())
    run_id = args.run_id or now.strftime("%Y%m%dT%H%M%SZ")
    run_dir = Path(args.runs_dir) / run_id
    if run_dir.exists():
        raise UsageError(f"run id already used: {run_dir}")
    run_dir.mkdir(parents=True)
    ledger = run_dir / "ledger.jsonl"
    first = {"event": "model"}
    if live is not None:
        label, model_name, recorded_at = LIVE_LABEL, live.model_name, now.isoformat()
        first["prompt_sha256"] = live.prompt_sha256
        model = RecordingModel(live.inner, run_dir / "model_replies.jsonl",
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
    try:
        result = run(args.question, model, args.corpus, ledger_path=ledger, budget=budget,
                     stop_file=args.stop_file)
    except ReplayExhausted as e:
        say(f"outcome: error (replay exhausted: {e})")
        say(f"ledger: {ledger}")
        return 2
    except ClaudeCliError as e:
        say(f"outcome: error (claude -p failed: {e})")
        say(f"ledger: {ledger}")
        return 2
    finally:
        if live is not None:
            attempts = run_dir / "claude_attempts.json"
            with open(attempts, "x", encoding="utf-8") as f:
                f.write(json.dumps(live.inner.attempts, indent=2, sort_keys=True) + "\n")
    say(f"outcome: {result.outcome}")
    say(f"ledger: {ledger}")
    if result.outcome != "verified":
        return 1
    proposal = make_proposal(result.answer, args.corpus, config)
    proposal_path = run_dir / "proposal.json"
    with open(proposal_path, "x", encoding="utf-8") as f:
        f.write(json.dumps(proposal, indent=2, sort_keys=True) + "\n")
    say(f"proposal: {proposal_path}")
    return 0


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
        if args.command == "approve":
            return _approve(args, input_fn, now_fn, say)
        return _apply(args, now_fn, say)
    except UsageError as e:
        say(f"error: {e}")
        return 2
