"""APPROVAL.md §2-§6 at check time: does the latest approval for a proposal count now?

    python scripts/gate_check.py proposals/<run_id>.json

1. Loads the latest line in approvals/approvals.jsonl whose scope.run_id is the proposal's
   run id (a later revocation line therefore wins).
2. Re-checks liveness of every item through the per-posting Greenhouse API, with the same
   allow-list and transport as scripts/run_js4.py (jobwatch.policy + jobwatch.transport):
   200 live, 404/410 gone, anything else (timeout, error, other status, non-Greenhouse
   board) unknown. With a STOP file present no request is made (all unknown).
3. Reads eval/eval_result.json (scripts/run_eval.py) and eval/eval_set.json; an eval item
   counts as on the shortlist if run_eval found it not skipped or its key is in the proposal.
4. Calls jobwatch.gate.decide, writes gates/<run_id>_<UTC>.json, prints the answer.

Exit: 0 APPROVE, 2 DEFER, 3 REFUSE, 1 unexpected error.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from jobwatch import checks, gate  # noqa: E402
from jobwatch.policy import Policy, PolicyViolation  # noqa: E402
from jobwatch.transport import TransportError, TransportTimeout, UrllibTransport  # noqa: E402
from run_js4 import STOP_NAME, greenhouse_posting_url  # noqa: E402

APPROVALS = ROOT / "approvals" / "approvals.jsonl"
EVAL_RESULT = ROOT / "eval" / "eval_result.json"
EVAL_SET = ROOT / "eval" / "eval_set.json"
ISO = "%Y-%m-%dT%H:%M:%SZ"
STAMP = "%Y%m%dT%H%M%SZ"
EXIT = {"APPROVE": 0, "DEFER": 2, "REFUSE": 3}


def latest_approval(run_id: str):
    if not APPROVALS.is_file():
        return None, None
    found, line_no = None, None
    for n, line in enumerate(APPROVALS.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        rec = json.loads(line)
        if isinstance(rec, dict) and (rec.get("scope") or {}).get("run_id") == run_id:
            found, line_no = rec, n
    return found, line_no


def recheck_liveness(items, boards, stop: bool, timeout: float):
    by_id = {b["id"]: b for b in boards}
    transport = None if stop else UrllibTransport(Policy(ROOT))
    out, detail = {}, {}
    for item in items:
        key = gate.item_key(item)
        board = by_id.get(item["board"])
        url = greenhouse_posting_url(board, str(item["id"])) if board else None
        if stop:
            out[key], detail[key] = "unknown", {"reason": "STOP present; no request made"}
            continue
        if url is None:
            out[key], detail[key] = "unknown", {"reason": "no per-posting Greenhouse API for this board"}
            continue
        checked_at = datetime.now(timezone.utc).strftime(ISO)
        try:
            resp = transport(url, timeout)
        except (TransportTimeout, TransportError) as exc:
            out[key], detail[key] = "unknown", {"url": url, "error": type(exc).__name__,
                                                "checked_at": checked_at}
            continue
        except PolicyViolation as exc:
            out[key], detail[key] = "unknown", {"url": url, "policy_violation": str(exc)}
            continue
        live = checks.check_live(resp.status)["result"]
        out[key] = {"live": "live", "gone": "gone"}.get(live, "unknown")
        detail[key] = {"url": url, "status": resp.status, "checked_at": checked_at}
    return out, detail


def eval_context(proposal):
    if not EVAL_RESULT.is_file():
        return None, {"reason": "eval/eval_result.json missing"}
    result = json.loads(EVAL_RESULT.read_text(encoding="utf-8"))
    on = set(result.get("eval_items_on_shortlist") or [])
    keys = {gate.item_key(i) for i in proposal.get("items") or []}
    if EVAL_SET.is_file():
        eval_keys = {f"{e['board']}:{e['id']}" for e in json.loads(EVAL_SET.read_text(encoding="utf-8"))["items"]}
        on |= eval_keys & keys
    ev = {"skip_rate": result.get("skip_rate"), "eval_items_on_shortlist": sorted(on)}
    return ev, {"eval_result_written_at": result.get("written_at"), **ev}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python scripts/gate_check.py")
    parser.add_argument("proposal", help="proposals/<run_id>.json")
    args = parser.parse_args(argv)
    proposal = json.loads(Path(args.proposal).read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    stop = (ROOT / STOP_NAME).exists()
    approval, line_no = latest_approval(proposal.get("run_id"))
    gate_config = json.loads((ROOT / "gate_config.json").read_text(encoding="utf-8"))
    boards = json.loads((ROOT / "boards.json").read_text(encoding="utf-8"))
    liveness, live_detail = recheck_liveness(proposal.get("items") or [], boards, stop,
                                             gate_config["request_timeout"])
    ev, ev_detail = eval_context(proposal)
    ctx = {"now": now.strftime(ISO), "stop_file": stop, "attention_budget": gate.ATTENTION_BUDGET,
           "eval": ev, "liveness": liveness}
    decision = gate.decide(proposal, approval, ctx)

    record = {"checked_at": ctx["now"], "proposal": str(Path(args.proposal)),
              "run_id": proposal.get("run_id"), **decision,
              "approval_used": {"line": line_no, **approval} if approval else None,
              "stop_file": stop, "eval": ev_detail, "liveness": liveness,
              "liveness_detail": live_detail}
    out = Policy(ROOT).check_path(ROOT / "gates" / f"{proposal.get('run_id')}_{now.strftime(STAMP)}.json",
                                  "write")
    out.parent.mkdir(exist_ok=True)
    with open(out, "x", encoding="utf-8") as f:
        f.write(json.dumps(record, indent=2, ensure_ascii=False) + "\n")

    print(f"answer={decision['answer']} reasons={','.join(decision['reasons'])}")
    print(f"approved={len(decision['approved_items'])} deferred={len(decision['deferred_items'])} "
          f"escalated={len(decision['escalated_items'])}")
    for k in decision["escalated_items"]:
        print(f"  escalated {k} -> {decision['escalated_to'][k]}")
    print(f"gate_record={out}")
    return EXIT[decision["answer"]]


if __name__ == "__main__":
    raise SystemExit(main())
