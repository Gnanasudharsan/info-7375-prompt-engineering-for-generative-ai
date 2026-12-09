"""APPROVAL.md §5: run the agent's skip decisions on eval/eval_set.json.

    python scripts/run_eval.py [--offline] [--run runs/<run id>]

For every item: filter v1.1 (C1, C4) on the stored raw posting (after re-checking its
raw_sha256), and for "dead" items also the per-posting Greenhouse liveness check through
jobwatch.policy + jobwatch.transport (200 live, 404/410 gone, else unknown; --offline makes
no request and records unknown). An item is skipped if the filter does not keep it or the
liveness check finds it gone. Writes eval/eval_result.json with per-item skipped / not
skipped and why, skip_rate (skipped / evaluated), eval_items_on_shortlist (every eval item
NOT skipped: the agent would have shortlisted it), and with --run the whole run's skip rate
from its filter.jsonl. Overwrites eval_result.json (a result, not a source); the previous
one is kept as eval_result.<its written_at>.json.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from jobwatch import checks  # noqa: E402
from jobwatch.filter import evaluate  # noqa: E402
from jobwatch.normalize import normalize  # noqa: E402
from jobwatch.policy import Policy, PolicyViolation  # noqa: E402
from jobwatch.transport import TransportError, TransportTimeout, UrllibTransport  # noqa: E402
from run_js4 import FILTER_CHANGES, FILTER_LABEL, greenhouse_posting_url  # noqa: E402

EVAL_SET = ROOT / "eval" / "eval_set.json"
EVAL_RESULT = ROOT / "eval" / "eval_result.json"
ISO = "%Y-%m-%dT%H:%M:%SZ"


def liveness(transport, boards, item, timeout):
    board = next((b for b in boards if b["id"] == item["board"]), None)
    url = greenhouse_posting_url(board, item["id"]) if board else None
    if url is None:
        return "unknown", {"reason": "no per-posting Greenhouse API for this board"}
    if transport is None:
        return "unknown", {"url": url, "reason": "--offline: no request made"}
    checked_at = datetime.now(timezone.utc).strftime(ISO)
    try:
        resp = transport(url, timeout)
    except (TransportTimeout, TransportError, PolicyViolation) as exc:
        return "unknown", {"url": url, "error": f"{type(exc).__name__}: {exc}", "checked_at": checked_at}
    result = checks.check_live(resp.status)["result"]
    return ({"live": "live", "gone": "gone"}.get(result, "unknown"),
            {"url": url, "status": resp.status, "checked_at": checked_at})


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python scripts/run_eval.py")
    parser.add_argument("--offline", action="store_true", help="no liveness requests (unknown)")
    parser.add_argument("--run", help="runs/<run id>: also report that run's skip rate")
    args = parser.parse_args(argv)
    eval_set = json.loads(EVAL_SET.read_text(encoding="utf-8"))
    boards = json.loads((ROOT / "boards.json").read_text(encoding="utf-8"))
    timeout = json.loads((ROOT / "gate_config.json").read_text(encoding="utf-8"))["request_timeout"]
    transport = None if args.offline else UrllibTransport(Policy(ROOT))

    rows = []
    for item in eval_set["items"]:
        key = f"{item['board']}:{item['id']}"
        raw_sha = hashlib.sha256(json.dumps(item["raw"], sort_keys=True, separators=(",", ":"),
                                            ensure_ascii=False).encode("utf-8")).hexdigest()
        if raw_sha != item["raw_sha256"]:
            print(f"refused: {key} raw posting changed since eval_set.json was built", file=sys.stderr)
            return 3
        f = evaluate(normalize("greenhouse", item["raw"]), changes=FILTER_CHANGES)
        why = []
        if f["decision"] != "keep":
            why.append(f"filter {f['decision']}: " + (", ".join(f"{r} ({f['matched'][r]!r})"
                                                              for r in f["rejected_by"])
                                                    or f"score {f['score']}"))
        live, live_ev = (None, None)
        if item["kind"] == "dead":
            live, live_ev = liveness(transport, boards, item, timeout)
            if live == "gone":
                why.append(f"liveness gone (HTTP {live_ev['status']})")
        skipped = bool(why)
        if not skipped:
            why.append(f"filter keep, score {f['score']}"
                       + (f"; liveness {live}" if live else "") + " -> NOT skipped")
        rows.append({"key": key, "kind": item["kind"], "case": item["case"], "planted": item["planted"],
                     "skipped": skipped, "why": why, "filter": {"decision": f["decision"],
                     "rejected_by": f["rejected_by"], "score": f["score"]},
                     "liveness": live, "liveness_evidence": live_ev})

    n_skipped = sum(r["skipped"] for r in rows)
    result = {"written_at": datetime.now(timezone.utc).strftime(ISO), "filter": FILTER_LABEL,
              "offline": args.offline, "evaluated": len(rows), "skipped": n_skipped,
              "skip_rate": round(n_skipped / len(rows), 4) if rows else 0.0,
              "eval_items_on_shortlist": [r["key"] for r in rows if not r["skipped"]],
              "items": rows}
    if args.run:
        lines = [json.loads(x) for x in (Path(args.run) / "filter.jsonl").read_text(encoding="utf-8")
                 .splitlines() if x.strip()]
        run_skipped = sum(x["decision"] != "keep" for x in lines)
        result["run"] = {"run_dir": args.run, "evaluated": len(lines), "skipped": run_skipped,
                         "skip_rate": round(run_skipped / len(lines), 4) if lines else 0.0}

    policy = Policy(ROOT)
    target = policy.check_path(EVAL_RESULT, "write")
    if target.exists():
        prev = json.loads(target.read_text(encoding="utf-8"))
        stamp = re.sub(r"[^0-9TZ-]", "", str(prev.get("written_at", "unknown"))) or "unknown"
        keep = policy.check_path(target.with_name(f"eval_result.{stamp}.json"), "write")
        if not keep.exists():
            keep.write_bytes(target.read_bytes())
    target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"eval skip_rate={result['skip_rate']} ({n_skipped}/{len(rows)}) "
          f"on_shortlist={result['eval_items_on_shortlist']}")
    if "run" in result:
        print(f"run skip_rate={result['run']['skip_rate']}")
    print(f"eval_result={EVAL_RESULT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
