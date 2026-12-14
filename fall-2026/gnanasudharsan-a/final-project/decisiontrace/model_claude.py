"""The live model: Claude Code's non-interactive print mode, `claude -p`.

The only module in decisiontrace/ that may start a process (action-surface map).
Flags follow my JS5 jobwatch/claude_judge.py (cli_flags, ClaudeCliRunner): one
fresh process per call, in a new empty temporary directory, with every tool,
MCP server, slash command and saved session disabled.

The loop's messages go on stdin as JSON, never in argv. Each attempt is
recorded in self.attempts without the system prompt text. Any failure raises
ClaudeCliError; a reply that is not a valid loop response comes back as
{"type": "invalid", ...} from parse_model_reply, and the loop handles it.
"""
import json
import subprocess
import tempfile
import uuid
from pathlib import Path

from .models import parse_model_reply

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = "claude-opus-5-5"
CLI_EXECUTABLE = "claude"  # resolved from PATH by the process launcher
CLI_TIMEOUT_SECONDS = 600


class ClaudeCliError(RuntimeError):
    """One `claude -p` attempt failed (process, exit status, or JSON envelope)."""


def cli_flags(model, system_prompt, session_id):
    """Flags for one `claude -p` call, as in JS5 claude_judge.cli_flags."""
    return [
        "-p",                                # non-interactive print mode
        "--model", model,
        "--system-prompt", system_prompt,    # replaces Claude Code's default system prompt
        "--output-format", "json",           # one JSON result envelope
        "--tools", "",                       # "" disables all built-in tools
        "--strict-mcp-config",               # no --mcp-config given, so no MCP servers
        "--safe-mode",                       # no CLAUDE.md, skills, plugins, hooks, MCP servers
        "--disable-slash-commands",
        "--permission-prompts", "none",      # anything that would prompt is denied
        "--no-session-persistence",          # nothing saved, nothing resumable
        "--session-id", session_id,          # a new UUID per call, so freshness is checkable
    ]


def redacted_command(executable, flags):
    """The command as saved: the system prompt text is replaced by a placeholder."""
    shown = [executable, *flags]
    shown[shown.index("--system-prompt") + 1] = "<system prompt text>"
    return shown


def check_workdir(workdir):
    """The CLI must never run in, or under, the project folder or the caller's cwd."""
    resolved = Path(workdir).resolve()
    for forbidden in (PROJECT_ROOT.resolve(), Path.cwd().resolve()):
        if resolved == forbidden or forbidden in resolved.parents:
            raise ClaudeCliError(f"refusing to run claude in {resolved} (inside {forbidden})")
    if any(resolved.iterdir()):
        raise ClaudeCliError(f"refusing to run claude in a non-empty directory: {resolved}")


def reported_models(envelope):
    usage = envelope.get("modelUsage")
    if isinstance(usage, dict):
        return sorted(usage)
    model = envelope.get("model")
    return [model] if isinstance(model, str) else []


class ClaudeCliModel:
    """model(messages) -> loop response, one fresh `claude -p` process per call."""

    def __init__(self, system_prompt, run=None, model=DEFAULT_MODEL,
                 executable=CLI_EXECUTABLE, timeout=CLI_TIMEOUT_SECONDS):
        self.system_prompt = system_prompt
        self._run = run
        self.model = model
        self.executable = executable
        self.timeout = timeout
        self.attempts = []

    def __call__(self, messages):
        # Kept, not removed, after the call, so the directory can be checked afterwards.
        workdir = Path(tempfile.mkdtemp(prefix="decisiontrace-claude-"))
        session_id = str(uuid.uuid4())
        flags = cli_flags(self.model, self.system_prompt, session_id)
        attempt = {"command": redacted_command(self.executable, flags),
                   "cwd": str(workdir),
                   "requested_session_id": session_id}
        self.attempts.append(attempt)
        check_workdir(workdir)
        stdin_text = json.dumps(messages, default=repr, ensure_ascii=False)
        run = self._run or subprocess.run
        try:
            proc = run([self.executable, *flags], input=stdin_text, capture_output=True,
                       text=True, cwd=str(workdir), timeout=self.timeout, check=False,
                       shell=False)
        except subprocess.TimeoutExpired:
            attempt["error"] = f"timed out after {self.timeout}s"
            raise ClaudeCliError(attempt["error"])
        except OSError as exc:
            attempt["error"] = f"{type(exc).__name__}: {exc}"
            raise ClaudeCliError(attempt["error"])

        attempt.update(returncode=proc.returncode, raw_stdout=proc.stdout, stderr=proc.stderr)
        try:
            envelope = json.loads(proc.stdout)
        except (TypeError, ValueError):
            raise ClaudeCliError(f"exit {proc.returncode}, stdout is not a JSON envelope")
        if not isinstance(envelope, dict):
            raise ClaudeCliError("JSON envelope is not an object")
        attempt.update(reported_session_id=envelope.get("session_id"),
                       reported_models=reported_models(envelope),
                       subtype=envelope.get("subtype"),
                       is_error=envelope.get("is_error"),
                       num_turns=envelope.get("num_turns"),
                       raw_text=envelope.get("result"))
        if proc.returncode != 0 or envelope.get("is_error"):
            raise ClaudeCliError(f"exit {proc.returncode}, is_error={envelope.get('is_error')!r}, "
                                 f"subtype={envelope.get('subtype')!r}")
        if not isinstance(envelope.get("result"), str):
            raise ClaudeCliError("JSON envelope has no string 'result'")
        return parse_model_reply(envelope["result"])
