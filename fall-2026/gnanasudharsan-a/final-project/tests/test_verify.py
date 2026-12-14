"""Contract: the verifier. It decides whether an answer may become a proposal.

It checks in plain Python: documents exist, quotes appear word for word
(whitespace collapsed), claim dates match the cited document's date, and the
answer's work_status equals the ticket's own Status: line.

It CANNOT check whether a true quote supports the claim's prose. That stays
with the human at the gate (see packet/pre-mortem.md, F6).
"""
import copy

from tests.conftest import EMAIL, abstain_answer, good_answer


def codes(result):
    return {f["code"] for f in result.failures}


def test_good_answer_passes(corpus):
    from decisiontrace.verify import verify_answer

    r = verify_answer(good_answer(), corpus)
    assert r.passed, r.failures


def test_correct_abstention_passes(corpus):
    from decisiontrace.verify import verify_answer

    assert verify_answer(abstain_answer(), corpus).passed


def test_abstain_with_claims_fails(corpus):
    from decisiontrace.verify import verify_answer

    a = abstain_answer()
    a["claims"] = good_answer()["claims"]
    assert "abstain_with_claims" in codes(verify_answer(a, corpus))


def test_answer_without_claims_fails(corpus):
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["claims"] = []
    assert "no_claims" in codes(verify_answer(a, corpus))


def test_fabricated_quote_fails(corpus):
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["claims"][1]["quote"] = "I'm approving a migration budget of $250,000"
    r = verify_answer(a, corpus)
    assert not r.passed and "quote_not_found" in codes(r)


def test_failure_names_the_claim(corpus):
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["claims"][1]["quote"] = "This sentence is not in the email at all."
    r = verify_answer(a, corpus)
    assert {"code": "quote_not_found", "claim_index": 1} in [
        {"code": f["code"], "claim_index": f["claim_index"]} for f in r.failures
    ]


def test_trivially_short_quote_fails(corpus):
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["claims"][0]["quote"] = "the"
    assert "quote_too_short" in codes(verify_answer(a, corpus))


def test_missing_doc_fails(corpus):
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["claims"][0]["doc_id"] = "2026-04-01_meeting_notes"
    assert "doc_not_found" in codes(verify_answer(a, corpus))


def test_wrong_date_fails(corpus):
    """October finding: ChatGPT tied the status to an unrelated document's date."""
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["claims"][1]["date"] = "2026-06-15"
    assert "date_mismatch" in codes(verify_answer(a, corpus))


def test_overstated_status_fails(corpus):
    """October finding: NotebookLM described an In Progress migration as finished."""
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["decision"]["work_status"] = "done"
    r = verify_answer(a, corpus)
    assert not r.passed and "status_mismatch" in codes(r)


def test_unknown_ticket_fails(corpus):
    from decisiontrace.verify import verify_answer

    a = good_answer()
    a["decision"]["ticket"] = "TRK-999"
    assert "ticket_not_found" in codes(verify_answer(a, corpus))


def test_schema_violation_fails_without_crashing(corpus):
    from decisiontrace.verify import verify_answer

    for broken in [{}, {"abstain": "yes"}, {"abstain": False, "claims": "x"}, None]:
        r = verify_answer(broken, corpus)
        assert not r.passed and "schema_invalid" in codes(r)


def test_verifier_does_not_mutate_the_answer(corpus):
    from decisiontrace.verify import verify_answer

    a = good_answer()
    before = copy.deepcopy(a)
    verify_answer(a, corpus)
    assert a == before
