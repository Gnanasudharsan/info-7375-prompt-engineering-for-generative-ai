"""Independent recount of postings per board from raw bodies. Does NOT import jobwatch.

Usage: python -I scripts/recount.py <run_dir>/raw [--boards boards.json]

For each board in boards.json it takes the highest attemptN body
(<board id with unsafe characters as "_">.attemptN.body or .body.gz) and counts the
posting list at the per-board path: greenhouse/ashby "jobs", lever the top-level list.
A body with no such list is null with a reason, never 0. Prints one JSON object.
Stdlib only, offline.
"""
import argparse
import gzip
import json
import re
import sys
from pathlib import Path


def body_for(raw_dir: Path, board_id: str):
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", board_id)
    pattern = re.compile(re.escape(safe) + r"\.attempt(\d+)\.body(\.gz)?$")
    found = []
    for p in raw_dir.iterdir():
        m = pattern.match(p.name)
        if m:
            found.append((int(m.group(1)), p.name))
    return raw_dir / max(found)[1] if found else None


def count(ats: str, data: bytes):
    try:
        doc = json.loads(data)
    except ValueError:
        return None, "not JSON"
    if ats == "lever":
        return (len(doc), None) if isinstance(doc, list) else (None, "top level is not a list")
    if isinstance(doc, dict) and isinstance(doc.get("jobs"), list):
        return len(doc["jobs"]), None
    return None, 'no "jobs" list'


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("raw_dir", type=Path)
    parser.add_argument("--boards", type=Path,
                        default=Path(__file__).resolve().parent.parent / "boards.json")
    args = parser.parse_args(argv)
    boards = json.loads(args.boards.read_text(encoding="utf-8"))
    out = {}
    for board in boards:
        path = body_for(args.raw_dir, board["id"])
        if path is None:
            out[board["id"]] = {"count": None, "file": None, "reason": "no raw body"}
            continue
        data = path.read_bytes()
        if path.name.endswith(".gz"):
            data = gzip.decompress(data)
        n, reason = count(board["ats"], data)
        out[board["id"]] = {"count": n, "file": path.name, "reason": reason}
    print(json.dumps({"recount": out, "tool": "scripts/recount.py (does not import jobwatch)"},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
