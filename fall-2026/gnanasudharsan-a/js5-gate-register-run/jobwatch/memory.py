"""Versioned, source-labeled shared memory (PLAN.md v2: S1, S6, §3 S1->S2 and S6 gates, §4).

    state = {"version": int, "last_run": {run_id, observed_at, source} | None,
             "postings": {"<board>:<posting id>": posting}}
    posting = {"board", "posting_id", "status": live|removed|not_observed,
               "source": replayed|live, "observed_at", "run_id",          # last real observation
               "status_source", "status_observed_at", "status_run_id",    # when the status was set
               "first_observed_at", ...observed fields..., "facts": {type: fact}}
    fact = {..., "source", "observed_at", ...}   # every remembered fact is labeled

CE1: a posting of a board whose fetch failed becomes not_observed, never removed, and
keeps its last real observation (source, observed_at, run_id, fields, facts).

write() takes a lock file created with O_EXCL (LockHeld if it exists), re-reads the
version on disk (StaleWrite unless it is still expected_version), then writes a temp
file in the same folder and renames it over memory.json (atomic on one filesystem).
Nothing is retried here.
"""
import json
import os
import tempfile
from pathlib import Path

SOURCES = ("replayed", "live")
STATUSES = ("live", "removed", "not_observed")
DIFF_KEYS = ("added", "removed", "still_present", "not_observed")
_RESERVED = frozenset({"board", "posting_id", "status", "source", "observed_at", "run_id",
                       "status_source", "status_observed_at", "status_run_id",
                       "first_observed_at", "facts"})


class MemoryInvalid(ValueError):
    """memory.json does not parse, or a fact has no source / observed_at (stop before S2)."""


class LockHeld(RuntimeError):
    """Another writer holds the lock file."""


class StaleWrite(RuntimeError):
    """memory.json is no longer at the version this writer read."""

    def __init__(self, expected_version, found_version):
        super().__init__(f"memory.json is at version {found_version}, "
                         f"this writer read version {expected_version}")
        self.expected_version = expected_version
        self.found_version = found_version


def empty_state() -> dict:
    return {"version": 0, "last_run": None, "postings": {}}


def dumps(obj) -> str:
    """The one serialization used for memory.json and diff files (byte comparisons)."""
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def lock_path(path) -> Path:
    path = Path(path)
    return path.with_name(path.name + ".lock")


# --- validation -------------------------------------------------------------------

def _is_text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_label(where: str, obj: dict) -> None:
    if obj.get("source") not in SOURCES:
        raise MemoryInvalid(f"{where}: source must be one of {SOURCES}, got {obj.get('source')!r}")
    if not _is_text(obj.get("observed_at")):
        raise MemoryInvalid(f"{where}: no observed_at")


def validate(state) -> dict:
    if not isinstance(state, dict):
        raise MemoryInvalid("memory is not a JSON object")
    version = state.get("version")
    if isinstance(version, bool) or not isinstance(version, int) or version < 0:
        raise MemoryInvalid(f"version must be a non-negative integer, got {version!r}")
    postings = state.get("postings")
    if not isinstance(postings, dict):
        raise MemoryInvalid("postings must be an object")
    last_run = state.get("last_run")
    if last_run is not None:
        if not isinstance(last_run, dict):
            raise MemoryInvalid("last_run must be an object or null")
        _check_label("last_run", last_run)
    for key, p in postings.items():
        if not isinstance(p, dict):
            raise MemoryInvalid(f"{key}: posting is not an object")
        _check_label(key, p)
        if p.get("status") not in STATUSES:
            raise MemoryInvalid(f"{key}: status must be one of {STATUSES}, got {p.get('status')!r}")
        if not (_is_text(p.get("board")) and _is_text(p.get("posting_id"))
                and key == f"{p['board']}:{p['posting_id']}"):
            raise MemoryInvalid(f"{key}: board / posting_id missing or not matching the key")
        facts = p.get("facts", {})
        if not isinstance(facts, dict):
            raise MemoryInvalid(f"{key}: facts must be an object")
        for name, fact in facts.items():
            if not isinstance(fact, dict):
                raise MemoryInvalid(f"{key}.facts.{name}: fact is not an object")
            _check_label(f"{key}.facts.{name}", fact)
    return state


def _check_run_meta(run_meta: dict) -> None:
    if not isinstance(run_meta, dict):
        raise ValueError("run_meta must be a dict")
    if run_meta.get("source") not in SOURCES:
        raise ValueError(f"run_meta source must be one of {SOURCES}")
    for k in ("observed_at", "run_id"):
        if not _is_text(run_meta.get(k)):
            raise ValueError(f"run_meta needs {k}")


# --- S1 ----------------------------------------------------------------------------

def _read(path: Path):
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    try:
        return validate(json.loads(text))
    except ValueError as exc:  # json.JSONDecodeError is a ValueError; MemoryInvalid too
        if isinstance(exc, MemoryInvalid):
            raise
        raise MemoryInvalid(f"{path.name} does not parse: {exc}") from exc


def load(path):
    """(state, version). Missing file -> (empty state, 0). Invalid -> MemoryInvalid."""
    state = _read(Path(path))
    if state is None:
        return empty_state(), 0
    return state, state["version"]


# --- S6: next state and diff ---------------------------------------------------------

def diff_between(old_state: dict, new_state: dict) -> dict:
    """Recomputable from the two states alone (the S6 gate recomputes it)."""
    old, new = old_state["postings"], new_state["postings"]
    diff = {k: [] for k in DIFF_KEYS}
    for key in sorted(new):
        status = new[key]["status"]
        before = old.get(key, {}).get("status")
        if status == "live":
            diff["still_present" if before in ("live", "not_observed") else "added"].append(key)
        elif status == "removed" and before in ("live", "not_observed"):
            diff["removed"].append(key)
        elif status == "not_observed":
            diff["not_observed"].append(key)
    diff["from_version"] = old_state["version"]
    diff["to_version"] = new_state["version"]
    diff["run"] = new_state.get("last_run")
    return diff


def build_next(state: dict, observations: dict, run_meta: dict):
    """(new_state, diff). Pure: `state` is not modified.

    observations: {board_id: {"ok": bool, "postings": {posting_id: {field: value,
                   optional "facts": {type: fact}}}}}
    run_meta: {"run_id", "observed_at", "source", optional "hold_removed": [keys]}.
    A key in hold_removed is a posting whose removal was contradicted by a check; it
    becomes not_observed instead of removed (a FAILED claim is not written as a fact).
    """
    validate(state)
    _check_run_meta(run_meta)
    label = {"source": run_meta["source"], "observed_at": run_meta["observed_at"],
             "run_id": run_meta["run_id"]}
    status_label = {"status_source": label["source"], "status_observed_at": label["observed_at"],
                    "status_run_id": label["run_id"]}
    hold = set(run_meta.get("hold_removed") or ())
    old = state["postings"]
    ok_boards = {b for b, o in observations.items() if o.get("ok")}

    new = {}
    for board in sorted(ok_boards):
        for pid, fields in observations[board].get("postings", {}).items():
            pid = str(pid)
            key = f"{board}:{pid}"
            clash = _RESERVED & set(fields) - {"facts"}
            if clash:
                raise ValueError(f"{key}: observed fields use reserved names {sorted(clash)}")
            facts = fields.get("facts") or {}
            for name, fact in facts.items():
                _check_label(f"{key}.facts.{name}", fact)
            record = {k: v for k, v in fields.items() if k != "facts"}
            record.update(board=board, posting_id=pid, status="live", **label, **status_label,
                          facts=json.loads(json.dumps(facts)),
                          first_observed_at=old.get(key, {}).get("first_observed_at",
                                                                 label["observed_at"]))
            new[key] = record

    for key, prior in old.items():
        if key in new:
            continue
        record = json.loads(json.dumps(prior))  # deep copy; keeps the last real observation
        if prior["status"] == "removed":
            new[key] = record                    # already removed: unchanged
            continue
        if prior["board"] in ok_boards and key not in hold:
            record["status"] = "removed"
        else:
            record["status"] = "not_observed"    # CE1: failed / unlisted board, or held removal
        record.update(status_label)
        new[key] = record

    new_state = {"version": state["version"] + 1,
                 "last_run": {"run_id": label["run_id"], "observed_at": label["observed_at"],
                              "source": label["source"]},
                 "postings": dict(sorted(new.items()))}
    validate(new_state)
    return new_state, diff_between(state, new_state)


# --- S6: write ------------------------------------------------------------------------

def write(path, state: dict, expected_version: int) -> int:
    """Write `state` as version expected_version + 1, or raise LockHeld / StaleWrite
    leaving memory.json unchanged. Returns the new version."""
    path = Path(path)
    validate(state)
    if state["version"] != expected_version + 1:
        raise ValueError(f"state is version {state['version']}, expected {expected_version + 1}")
    lock = lock_path(path)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        raise LockHeld(f"{lock.name} exists: another writer is active") from None
    tmp_name = None
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps({"pid": os.getpid(), "expected_version": expected_version}) + "\n")
        on_disk = _read(path)
        found = 0 if on_disk is None else on_disk["version"]
        if found != expected_version:
            raise StaleWrite(expected_version, found)
        handle, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
        with os.fdopen(handle, "w", encoding="utf-8") as f:
            f.write(dumps(state))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
        tmp_name = None
        return state["version"]
    finally:
        if tmp_name is not None and os.path.exists(tmp_name):
            os.unlink(tmp_name)
        os.unlink(lock)
