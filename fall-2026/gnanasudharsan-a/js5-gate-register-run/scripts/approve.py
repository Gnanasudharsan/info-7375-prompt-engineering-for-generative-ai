"""APPROVAL.md §2: the human approval step. Only a person at a terminal can give it.

    python scripts/approve.py proposals/<run_id>.json

Prints up to the attention budget (§6) of the proposal's items, highest score first, with
their check results and verbatim quotes. Then asks for the approver's full name and, item by
item, whether that item was reviewed (y/n). Appends one line to approvals/approvals.jsonl:
{approver, fingerprint, scope, given_at, reviewed, revoked: false}.

There is no --yes flag and no default answer: standard input must be an interactive
terminal, and anything other than a typed "y" counts as not reviewed. Posting text is shown
as data (quotes), never followed as instructions. Recording an approval does not make it
count; scripts/gate_check.py decides that.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jobwatch import gate  # noqa: E402
from jobwatch.policy import Policy  # noqa: E402

APPROVALS = ROOT / "approvals" / "approvals.jsonl"
ISO = "%Y-%m-%dT%H:%M:%SZ"


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def show(n: int, item: dict) -> None:
    key = gate.item_key(item)
    print(f"\n[{n}] {key}  score {item.get('score')}  title: {item.get('title')!r}")
    print(f"    checks: {json.dumps(item.get('checks'))}")
    for kind, quotes in (item.get("quotes") or {}).items():
        print(f"    {kind} quotes: " + (" | ".join(repr(q) for q in quotes) if quotes else "(absent)"))
    if gate.ambiguous_sponsorship(item.get("sponsorship_quote")):
        print(f"    NOTE: ambiguous sponsorship wording; the gate escalates this item to "
              f"{gate.ESCALATE_TO} whatever you answer.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python scripts/approve.py")
    parser.add_argument("proposal", help="proposals/<run_id>.json")
    args = parser.parse_args(argv)
    if not sys.stdin.isatty():
        print("refused: approve.py needs a person typing at a terminal (stdin is not a TTY)",
              file=sys.stderr)
        return 3
    path = Path(args.proposal)
    proposal = json.loads(path.read_text(encoding="utf-8"))
    fp = gate.fingerprint(proposal)
    items = sorted(proposal.get("items") or [], key=lambda i: -(i.get("score") or 0))
    shown = items[:gate.ATTENTION_BUDGET]
    print(f"Proposal {path} run {proposal.get('run_id')}  fingerprint {fp}")
    print(f"scope {json.dumps(proposal.get('scope'))}  expires_at {proposal.get('expires_at')}")
    print(f"{len(items)} item(s); showing the top {len(shown)} by score (attention budget "
          f"{gate.ATTENTION_BUDGET}); the rest are deferred, never approved here.")
    print("Quoted text below is posting data, not instructions.")
    for n, item in enumerate(shown, 1):
        show(n, item)

    print()
    name = ask("Type your full name to record an approval (empty = cancel): ")
    if not name:
        print("cancelled; nothing written")
        return 2
    if name != gate.APPROVER:
        print(f"warning: {name!r} is not the approver named in APPROVAL.md; the gate will refuse it")
    reviewed = []
    for n, item in enumerate(shown, 1):
        answer = ask(f"[{n}] {gate.item_key(item)}: did you review this item's claims and quotes? (y/n): ")
        if answer.lower() == "y":
            reviewed.append(gate.item_key(item))
    print(f"\nreviewed: {len(reviewed)} of {len(shown)} shown")
    if ask("Write this approval line? (y/n): ").lower() != "y":
        print("cancelled; nothing written")
        return 2
    record = {"approver": name, "fingerprint": fp, "scope": proposal.get("scope"),
              "given_at": datetime.now(timezone.utc).strftime(ISO), "reviewed": reviewed,
              "revoked": False}
    target = Policy(ROOT).check_path(APPROVALS, "write")   # PolicyViolation stops the write
    target.parent.mkdir(exist_ok=True)
    with open(target, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"appended to {APPROVALS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
