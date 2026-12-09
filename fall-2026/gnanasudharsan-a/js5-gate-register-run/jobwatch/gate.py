"""APPROVAL.md (2026-12-08) as code: the fingerprint (§3) and the gate's answer (§2, §4, §6).

    fingerprint(proposal)            sha256 of canonical JSON (sorted keys, no whitespace)
    decide(proposal, approval, ctx)  {"answer": APPROVE | REFUSE | DEFER, "reasons": [...],
                                      "approved_items", "deferred_items", "escalated_items",
                                      "escalated_to": {item key: who}}

ctx = {"now": ISO time, "stop_file": bool, "attention_budget": int,
       "eval": {"skip_rate": float, "eval_items_on_shortlist": [keys]} or None,
       "liveness": {item key: "live" | "gone" | "unknown"}}

Order: whole-proposal refusals -> REFUSE; STOP or unknown liveness -> DEFER (nothing
approved); then per item: ambiguous sponsorship wording -> escalated, reviewed -> approved,
the rest -> deferred. Pure and offline: no clock, no files, no network.
"""
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone

APPROVER = "Gnanasudharsan Ashokumar"          # §2.1: the only approver
ATTENTION_BUDGET = 8                            # §6
MIN_SKIP_RATE = 0.5                             # §2.4
MAX_LIFETIME = timedelta(hours=48)              # §1
ESCALATE_TO = "the candidate or an immigration advisor (not the operator)"   # §4

# §4 ESCALATE: sponsorship / work-authorization wording that is ambiguous for this candidate.
# One place for every pattern; matched case-insensitively on the item's sponsorship quote.
_APOS = "['’]"
AMBIGUOUS_SPONSORSHIP_PATTERNS = tuple(re.compile(p, re.I) for p in (
    # Anthropic boilerplate: "we aren't able to successfully sponsor visas for every role and every candidate"
    rf"(?:aren{_APOS}t|are not|not)\s+(?:always\s+)?able\s+to\s+(?:successfully\s+)?sponsor\w*"
    r"[^.]{0,60}\bevery\s+(?:role|candidate|position)",
    r"sponsor\w*[^.]{0,60}\bnot\s+(?:available\s+)?for\s+(?:every|all)\s+(?:roles?|candidates?|positions?)",
    r"sponsor\w*[^.]{0,60}\b(?:case[- ]by[- ]case|depending\s+on|depends\s+on|may\s+be\s+(?:available|possible))",
    r"\bmay\s+(?:be\s+able\s+to\s+)?sponsor",
    r"sponsor\w*\s+(?:visas?\s+)?(?:only\s+)?for\s+(?:some|certain|select|specific)\s+(?:roles?|positions?|candidates?)",
    r"sponsor\w*\s+visas?\s+for\s+placements?\s+of",          # residency: conditional on placement length
))


def canonical_json(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(proposal: dict) -> str:
    return hashlib.sha256(canonical_json(proposal)).hexdigest()


def item_key(item: dict) -> str:
    return f"{item['board']}:{item['id']}"


def ambiguous_sponsorship(quote) -> bool:
    return isinstance(quote, str) and any(p.search(quote) for p in AMBIGUOUS_SPONSORSHIP_PATTERNS)


def parse_time(value) -> datetime:
    """ISO 8601; 'Z' accepted; a naive time is refused (ValueError)."""
    t = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError(f"time without a zone: {value!r}")
    return t.astimezone(timezone.utc)


def decide(proposal: dict, approval, ctx: dict) -> dict:
    items = proposal.get("items") or []
    keys = [item_key(i) for i in items]
    escalated = [k for k, i in zip(keys, items) if ambiguous_sponsorship(i.get("sponsorship_quote"))]
    out = {"answer": None, "reasons": [], "approved_items": [], "deferred_items": [],
           "escalated_items": escalated, "escalated_to": {k: ESCALATE_TO for k in escalated},
           "fingerprint": fingerprint(proposal)}
    refuse, defer = [], []

    # --- §2.1-§2.3: does the approval count? ----------------------------------------------
    if not isinstance(approval, dict):
        refuse.append("no_approval")
        approval = {}
    else:
        if str(approval.get("approver", "")).strip() != APPROVER:
            refuse.append("approver_not_allowed")
        if approval.get("revoked") is not False:
            refuse.append("revoked")
        if approval.get("fingerprint") != out["fingerprint"]:
            refuse.append("fingerprint_mismatch")
        if approval.get("scope") != proposal.get("scope"):
            refuse.append("scope_mismatch")
    try:
        now, created, expires = (parse_time(ctx["now"]), parse_time(proposal["created_at"]),
                                 parse_time(proposal["expires_at"]))
        if not now < expires:
            refuse.append("expired")
        if expires - created > MAX_LIFETIME:
            refuse.append("expiry_over_48h")
    except (KeyError, TypeError, ValueError):
        refuse.append("bad_time")

    # --- §2.4: the evaluation set ----------------------------------------------------------
    ev = ctx.get("eval")
    if not isinstance(ev, dict) or not isinstance(ev.get("skip_rate"), (int, float)):
        refuse.append("eval_missing")
    else:
        if ev["skip_rate"] < MIN_SKIP_RATE:
            refuse.append("skip_rate_below_half")
        if ev.get("eval_items_on_shortlist"):
            refuse.append("eval_item_on_shortlist")

    # --- §2.5 / §6: reviewed items and the attention budget ---------------------------------
    budget = ctx.get("attention_budget", ATTENTION_BUDGET)
    reviewed = set(approval.get("reviewed") or [])
    if reviewed - set(keys):
        refuse.append("reviewed_item_not_in_proposal")
    if len(reviewed & set(keys)) > budget:
        refuse.append("over_attention_budget")

    # --- §2.6: liveness in the run, and the re-check now -------------------------------------
    run_live = [str((i.get("checks") or {}).get("live")) for i in items]
    if any(r == "FAIL" for r in run_live):
        refuse.append("liveness_failed_in_run")
    elif any(r != "PASS" for r in run_live):
        defer.append("liveness_unknown_in_run")
    now_live = [(ctx.get("liveness") or {}).get(k, "unknown") for k in keys]
    if any(s == "gone" for s in now_live):
        refuse.append("item_gone")
    elif any(s != "live" for s in now_live):
        defer.append("liveness_unknown")

    # --- §2.7: the pause switch ---------------------------------------------------------------
    if ctx.get("stop_file"):
        defer.append("stopped")

    if refuse:
        out.update(answer="REFUSE", reasons=refuse + defer)
        return out
    if defer:
        out.update(answer="DEFER", reasons=defer,
                   deferred_items=[k for k in keys if k not in escalated])
        return out

    # --- per item: escalate, approve, or defer (never auto-approved) ------------------------
    approved = [k for k in keys if k in reviewed and k not in escalated]
    deferred = [k for k in keys if k not in reviewed and k not in escalated]
    reasons = []
    if deferred:
        reasons.append("not_reviewed_deferred")
    if escalated:
        reasons.append("escalated")
    if approved:
        out.update(answer="APPROVE", reasons=reasons or ["all_conditions_hold"])
    else:
        out.update(answer="DEFER", reasons=reasons + ["nothing_approved"])
    out.update(approved_items=approved, deferred_items=deferred)
    return out
