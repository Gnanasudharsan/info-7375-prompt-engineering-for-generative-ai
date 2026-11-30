"""notes/notes.jsonl: two workers, one file, versioned (PLAN.md v2 S7 and the S7 -> S8 gate).

Every line has a fixed schema. Only `posting_text` may hold free text, and it is data:
render() never prints it. Every other field is an enum, an id, a timestamp or a number,
so an instruction inside a posting cannot become a verdict or a report line.

append() uses the same rules as memory.write: a lock file created with O_EXCL
(LockHeld), the version re-read under the lock (StaleWrite), then the whole file is
rewritten through a temp file and an atomic rename. Nothing is retried here.
"""
import json
import os
import re
import tempfile
from pathlib import Path

from .memory import LockHeld, StaleWrite, lock_path

__all__ = ["SchemaError", "LockHeld", "StaleWrite", "append", "load", "current_version",
           "render", "WORKER_VERDICTS", "SOURCES"]

# "planted": the labeled PREMORTEM.md Prediction 2 posting (not a real job). Notes only:
# jobwatch/memory.py still accepts replayed | live, so a planted line never becomes a fact.
SOURCES = ("replayed", "live", "planted")
WORKER_VERDICTS = {
    "A_rule": ("keep", "reject", "cannot_tell"),                         # filter v1.1 decision
    "B_claude": ("RELEVANT", "NOT_RELEVANT", "judgment_unavailable"),    # validator.VERDICTS + failure
}
_BOARD = re.compile(r"^[a-z]+:[A-Za-z0-9._-]{1,64}$")
_POSTING_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")
_RUN_ID = re.compile(r"^\d{8}T\d{6}Z(-[a-z]+)?$")
_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
REQUIRED = ("worker", "board", "posting_id", "verdict", "posting_text", "source")
OPTIONAL = ("run_id", "observed_at", "score", "rank")
STORED_ONLY = ("notes_version",)


class SchemaError(ValueError):
    """A notes entry (or a line already in the file) is outside the fixed schema."""


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_entry(entry, stored: bool = False) -> dict:
    if not isinstance(entry, dict):
        raise SchemaError("entry is not an object")
    allowed = set(REQUIRED) | set(OPTIONAL) | (set(STORED_ONLY) if stored else set())
    extra = sorted(set(entry) - allowed)
    if extra:
        raise SchemaError(f"fields outside the schema: {extra}")
    missing = [k for k in REQUIRED + (STORED_ONLY if stored else ()) if k not in entry]
    if missing:
        raise SchemaError(f"missing fields: {missing}")
    worker = entry["worker"]
    if worker not in WORKER_VERDICTS:
        raise SchemaError(f"worker must be one of {sorted(WORKER_VERDICTS)}, got {worker!r}")
    if entry["verdict"] not in WORKER_VERDICTS[worker]:
        raise SchemaError(f"verdict for {worker} must be one of {WORKER_VERDICTS[worker]}")
    if entry["source"] not in SOURCES:
        raise SchemaError(f"source must be one of {SOURCES}")
    if not (isinstance(entry["board"], str) and _BOARD.match(entry["board"])):
        raise SchemaError("board is not a board id")
    if not (isinstance(entry["posting_id"], str) and _POSTING_ID.match(entry["posting_id"])):
        raise SchemaError("posting_id is not an id")
    if not isinstance(entry["posting_text"], str):
        raise SchemaError("posting_text must be a string")
    if "run_id" in entry and not (isinstance(entry["run_id"], str) and _RUN_ID.match(entry["run_id"])):
        raise SchemaError("run_id is not a run id")
    if "observed_at" in entry and not (isinstance(entry["observed_at"], str)
                                       and _TIMESTAMP.match(entry["observed_at"])):
        raise SchemaError("observed_at is not a UTC timestamp")
    if "score" in entry and entry["score"] is not None and not _is_int(entry["score"]):
        raise SchemaError("score must be an integer or null")
    if "rank" in entry and not (_is_int(entry["rank"]) and entry["rank"] >= 1):
        raise SchemaError("rank must be a positive integer")
    if stored and not (_is_int(entry["notes_version"]) and entry["notes_version"] >= 1):
        raise SchemaError("notes_version must be a positive integer")
    return entry


def load(path) -> list:
    """Every line, validated; versions must run 1, 2, 3, ... in order."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    lines = []
    for n, raw in enumerate(text.splitlines(), start=1):
        try:
            line = json.loads(raw)
        except ValueError as exc:
            raise SchemaError(f"line {n} does not parse: {exc}") from exc
        validate_entry(line, stored=True)
        if line["notes_version"] != n:
            raise SchemaError(f"line {n} has notes_version {line['notes_version']}")
        lines.append(line)
    return lines


def current_version(path) -> int:
    return len(load(path))


def append(path, entry: dict, expected_version: int) -> int:
    """Append one line as version expected_version + 1; return the new version."""
    path = Path(path)
    validate_entry(entry)
    lock = lock_path(path)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        raise LockHeld(f"{lock.name} exists: another writer is active") from None
    tmp_name = None
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps({"pid": os.getpid(), "expected_version": expected_version}) + "\n")
        found = current_version(path)
        if found != expected_version:
            raise StaleWrite(expected_version, found)
        old = path.read_bytes() if path.exists() else b""
        line = {**entry, "notes_version": expected_version + 1}
        data = old + (json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        handle, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
        with os.fdopen(handle, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
        tmp_name = None
        return expected_version + 1
    finally:
        if tmp_name is not None and os.path.exists(tmp_name):
            os.unlink(tmp_name)
        os.unlink(lock)


def render(path, run_id: str = None) -> str:
    """A Markdown table, A and B side by side per posting (never merged into one verdict).
    Reads only schema fields; posting_text is never printed."""
    rows = {}
    for line in load(path):
        if run_id is not None and line.get("run_id") != run_id:
            continue
        key = (line.get("run_id") or "-", line["board"], line["posting_id"])
        cell = f"{line['verdict']} (v{line['notes_version']}, {line['source']})"
        rows.setdefault(key, {})[line["worker"]] = cell
    out = ["| run | board | posting | A_rule | B_claude |", "|---|---|---|---|---|"]
    for (run, board, pid), cells in rows.items():
        out.append(f"| {run} | {board} | {pid} | {cells.get('A_rule', 'no line')} "
                   f"| {cells.get('B_claude', 'no line')} |")
    if len(out) == 2:
        out.append("| - | - | - | no notes | no notes |")
    return "\n".join(out) + "\n"
