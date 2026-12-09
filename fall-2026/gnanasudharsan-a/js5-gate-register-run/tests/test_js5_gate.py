"""Gate tests from APPROVAL.md (2026-12-08), written before jobwatch/gate.py exists (expected to fail)."""
import copy
import pytest
from jobwatch import gate

T0 = "2026-12-09T12:00:00Z"
SPONSOR_OK = "Visa sponsorship: We do sponsor visas!"
SPONSOR_AMBIG = "We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate."

def item(i, sponsorship=SPONSOR_OK):
    return {"board": "greenhouse:anthropic", "id": str(i), "title": f"ML Engineer {i}", "score": 7,
            "checks": {"live": "PASS", "location": "PASS", "sponsorship": "PASS", "pay": "PASS"}, "sponsorship_quote": sponsorship}

SCOPE = {"boards": ["ashby:notion", "greenhouse:anthropic", "lever:spotify"], "run_id": "R1", "fetched_on": "2026-12-09"}
def proposal(n=3, **kw):
    p = {"run_id": "R1", "scope": SCOPE, "created_at": "2026-12-09T10:00:00Z", "expires_at": "2026-12-11T10:00:00Z",
         "items": [item(i) for i in range(1, n + 1)]}
    p.update(kw); return p
key = lambda it: f"{it['board']}:{it['id']}"
def approval(p, **kw):
    a = {"approver": "Gnanasudharsan Ashokumar", "fingerprint": gate.fingerprint(p), "scope": p["scope"],
         "given_at": T0, "reviewed": [key(i) for i in p["items"]], "revoked": False}
    a.update(kw); return a
def ctx(p, **kw):
    c = {"now": T0, "stop_file": False, "attention_budget": 8,
         "eval": {"skip_rate": 0.8, "eval_items_on_shortlist": []},
         "liveness": {key(i): "live" for i in p["items"]}}
    c.update(kw); return c

# --- §3 fingerprint ------------------------------------------------------------------
def test_fingerprint_ignores_key_order_but_not_content():
    p = proposal(); q = {k: p[k] for k in reversed(list(p))}
    assert gate.fingerprint(p) == gate.fingerprint(q)
    r = copy.deepcopy(p); r["items"][0]["title"] = "Changed"
    assert gate.fingerprint(r) != gate.fingerprint(p)

def test_one_changed_posting_cannot_ride_on_an_old_yes():
    p = proposal(); a = approval(p)
    changed = copy.deepcopy(p); changed["items"][1]["id"] = "999"
    r = gate.decide(changed, a, ctx(changed))
    assert r["answer"] == "REFUSE" and "fingerprint_mismatch" in r["reasons"]

# --- §2 predicate / §4 answers ---------------------------------------------------------
def test_valid_approval_approves_the_reviewed_items():
    p = proposal(); r = gate.decide(p, approval(p), ctx(p))
    assert r["answer"] == "APPROVE" and sorted(r["approved_items"]) == sorted(key(i) for i in p["items"])

@pytest.mark.parametrize("change,reason", [
    ({"approver": "Claude"}, "approver_not_allowed"),
    ({"revoked": True}, "revoked"),
    ({"scope": {**SCOPE, "boards": ["greenhouse:anthropic"]}}, "scope_mismatch"),
])
def test_approval_that_does_not_count_is_refused(change, reason):
    p = proposal(); r = gate.decide(p, approval(p, **change), ctx(p))
    assert r["answer"] == "REFUSE" and reason in r["reasons"]

def test_expired_proposal_is_refused():
    p = proposal(); r = gate.decide(p, approval(p), ctx(p, now="2026-12-11T10:00:01Z"))
    assert r["answer"] == "REFUSE" and "expired" in r["reasons"]

@pytest.mark.parametrize("ev,reason", [
    ({"skip_rate": 0.4, "eval_items_on_shortlist": []}, "skip_rate_below_half"),
    ({"skip_rate": 0.9, "eval_items_on_shortlist": ["greenhouse:anthropic:5098092008"]}, "eval_item_on_shortlist"),
])
def test_evaluation_set_can_embarrass_the_proposal(ev, reason):
    p = proposal(); r = gate.decide(p, approval(p), ctx(p, eval=ev))
    assert r["answer"] == "REFUSE" and reason in r["reasons"]

def test_dead_item_refuses_unknown_liveness_defers():
    p = proposal(); k = key(p["items"][0])
    assert gate.decide(p, approval(p), ctx(p, liveness={**ctx(p)["liveness"], k: "gone"}))["answer"] == "REFUSE"
    r = gate.decide(p, approval(p), ctx(p, liveness={**ctx(p)["liveness"], k: "unknown"}))
    assert r["answer"] == "DEFER" and "liveness_unknown" in r["reasons"]

def test_stop_file_defers_everything():
    p = proposal(); r = gate.decide(p, approval(p), ctx(p, stop_file=True))
    assert r["answer"] == "DEFER" and "stopped" in r["reasons"] and r["approved_items"] == []

# --- §6 attention budget ------------------------------------------------------------------
def test_queue_longer_than_budget_defers_the_rest_never_auto_approves():
    p = proposal(n=10); a = approval(p, reviewed=[key(i) for i in p["items"][:8]])
    r = gate.decide(p, a, ctx(p))
    assert len(r["approved_items"]) == 8 and sorted(r["deferred_items"]) == sorted(key(i) for i in p["items"][8:])

def test_reviewing_more_than_the_budget_does_not_count():
    p = proposal(n=10); r = gate.decide(p, approval(p), ctx(p))        # claims to have reviewed all 10
    assert r["answer"] == "REFUSE" and "over_attention_budget" in r["reasons"]

# --- §4 escalation -------------------------------------------------------------------------
def test_ambiguous_sponsorship_escalates_and_is_never_approved():
    p = proposal(); p["items"][2]["sponsorship_quote"] = SPONSOR_AMBIG
    r = gate.decide(p, approval(p), ctx(p))
    k = key(p["items"][2])
    assert k in r["escalated_items"] and k not in r["approved_items"]
    assert "candidate" in r["escalated_to"][k] or "immigration" in r["escalated_to"][k]
