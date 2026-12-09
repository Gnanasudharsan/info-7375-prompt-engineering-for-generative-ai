"""APPROVAL.md §1: write proposals/<run_id>.json from one JS4/JS5 run folder.

    python scripts/make_proposal.py runs/<run id>

Reads the run's summary.json (kept postings, S4 claims), checks.json (S5 results) and
postings.jsonl (titles). Each item: board, id, title, score, rank, the S5 result for live,
location, sponsorship and pay, and their verbatim quotes. scope = the boards the run
fetched successfully, the run id and the date the boards were observed. expires_at =
created_at + 48 h. Never overwrites an existing proposal (exit 3). No network.
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jobwatch.gate import MAX_LIFETIME  # noqa: E402
from jobwatch.policy import Policy, PolicyViolation  # noqa: E402

ISO = "%Y-%m-%dT%H:%M:%SZ"
CHECK_TYPES = ("live", "location", "sponsorship", "pay")


def build(run_dir: Path, now: datetime) -> dict:
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    checks = json.loads((run_dir / "checks.json").read_text(encoding="utf-8"))
    titles = {}
    for line in (run_dir / "postings.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            p = json.loads(line)
            titles[f"{p['board']}:{p['id']}"] = p.get("title")
    claims = {c["id"]: c for c in summary["claims"]}
    results = {r["claim_id"]: r for r in checks["results"]}

    items = []
    for k in summary["kept"]:
        key = f"{k['board']}:{k['posting_id']}"
        res = {t: results.get(f"{key}:{t}", {}).get("result", "missing") for t in CHECK_TYPES}
        quotes = {t: [q["text"] for q in claims.get(f"{key}:{t}", {}).get("quotes", [])]
                  for t in ("location", "sponsorship", "pay")}
        live_ev = results.get(f"{key}:live", {}).get("evidence", {})
        items.append({
            "board": k["board"], "id": k["posting_id"], "title": titles.get(key),
            "score": k["score"], "rank": k["rank"], "checks": res, "quotes": quotes,
            "sponsorship_status": claims.get(f"{key}:sponsorship", {}).get("status", "missing"),
            "sponsorship_quote": " ".join(quotes["sponsorship"]) or None,
            "live_evidence": {f: live_ev.get(f) for f in ("status", "checked_at", "url")
                              if f in live_ev} or {"note": live_ev.get("note") or live_ev.get("reason")},
        })

    ok_boards = sorted(b for b, c in summary["counts"].items() if c.get("postings") is not None)
    return {
        "run_id": summary["run_id"], "mode": summary.get("mode"), "source": summary.get("source"),
        "filter": summary.get("filter"),
        "scope": {"boards": ok_boards, "run_id": summary["run_id"],
                  "fetched_on": summary["observed_at"][:10]},
        "created_at": now.strftime(ISO),
        "expires_at": (now + MAX_LIFETIME).strftime(ISO),
        "items": items,
        "run_files": {name: hashlib.sha256((run_dir / name).read_bytes()).hexdigest()
                      for name in ("summary.json", "checks.json", "postings.jsonl")},
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python scripts/make_proposal.py")
    parser.add_argument("run_dir", help="runs/<run id>")
    args = parser.parse_args(argv)
    run_dir = Path(args.run_dir)
    run_dir = run_dir if run_dir.is_absolute() else Path.cwd() / run_dir
    missing = [n for n in ("summary.json", "checks.json", "postings.jsonl") if not (run_dir / n).is_file()]
    if missing:
        print(f"refused: {run_dir} lacks {missing} (the run must have reached S5)", file=sys.stderr)
        return 3
    proposal = build(run_dir, datetime.now(timezone.utc))
    try:
        out = Policy(ROOT).check_path(ROOT / "proposals" / f"{proposal['run_id']}.json", "write")
    except PolicyViolation as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    out.parent.mkdir(exist_ok=True)
    try:
        with open(out, "x", encoding="utf-8") as f:   # never overwrite (APPROVAL.md §1)
            f.write(json.dumps(proposal, indent=2, ensure_ascii=False) + "\n")
    except FileExistsError:
        print(f"refused: {out} already exists; a proposal is never edited or replaced", file=sys.stderr)
        return 3
    print(f"proposal={out} items={len(proposal['items'])} expires_at={proposal['expires_at']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
