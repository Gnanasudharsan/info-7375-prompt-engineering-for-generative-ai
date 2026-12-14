"""The verifier: decides whether an answer may become a proposal.

Plain Python checks only: schema, cited documents exist inside the corpus,
quotes appear word for word (whitespace collapsed, case-sensitive), claim dates
match the cited document's date, and work_status equals the ticket's own
Status: line. A stated decision must cite a ticket (status_unverifiable
otherwise); an answer with decision=None makes no status claim.

It cannot check whether a true quote supports the claim's prose. That stays
with the human at the gate (packet/pre-mortem.md, F6).
"""
from dataclasses import dataclass, field

from .corpus import CorpusError, doc_date, load_doc
from .status import STATUSES, ticket_status

MIN_QUOTE_CHARS = 12
_TOP_KEYS = {"question", "abstain", "decision", "claims"}
_DECISION_KEYS = {"summary", "work_status", "ticket"}
_CLAIM_REQUIRED = {"text", "doc_id", "quote"}
_CLAIM_OPTIONAL = {"date"}


@dataclass
class VerifyResult:
    passed: bool
    failures: list = field(default_factory=list)


def _collapse(s):
    return " ".join(s.split())


def _schema_ok(answer):
    if not isinstance(answer, dict) or set(answer) != _TOP_KEYS:
        return False
    if not isinstance(answer["question"], str) or not isinstance(answer["abstain"], bool):
        return False
    d = answer["decision"]
    if d is not None:
        if not isinstance(d, dict) or set(d) != _DECISION_KEYS:
            return False
        if not isinstance(d["summary"], str) or d["work_status"] not in STATUSES:
            return False
        if d["ticket"] is not None and not isinstance(d["ticket"], str):
            return False
    if answer["abstain"] and d is not None:
        return False
    if not isinstance(answer["claims"], list):
        return False
    for c in answer["claims"]:
        if not isinstance(c, dict):
            return False
        keys = set(c)
        if not _CLAIM_REQUIRED <= keys or not keys <= _CLAIM_REQUIRED | _CLAIM_OPTIONAL:
            return False
        if not all(isinstance(v, str) for v in c.values()):
            return False
    return True


def verify_answer(answer, root):
    def fail(code, claim_index=None):
        failures.append({"code": code, "claim_index": claim_index})

    failures = []
    if not _schema_ok(answer):
        fail("schema_invalid")
        return VerifyResult(False, failures)

    claims = answer["claims"]
    if answer["abstain"]:
        if claims:
            fail("abstain_with_claims")
        return VerifyResult(not failures, failures)

    if not claims:
        fail("no_claims")

    for i, c in enumerate(claims):
        quote = _collapse(c["quote"])
        if len(quote) < MIN_QUOTE_CHARS:
            fail("quote_too_short", i)
        try:
            text = load_doc(root, c["doc_id"])
        except CorpusError as e:
            fail(e.code, i)  # doc_not_found, outside_corpus or unlabeled_source
            continue
        if len(quote) >= MIN_QUOTE_CHARS and quote not in _collapse(text):
            fail("quote_not_found", i)
        if "date" in c and c["date"] != doc_date(c["doc_id"]):
            fail("date_mismatch", i)

    d = answer["decision"]
    if d is not None:
        if d["ticket"] is None:
            # R1 (Contract 2): a stated work_status needs a ticket to check it against.
            fail("status_unverifiable")
        else:
            actual = ticket_status(root, d["ticket"])
            if actual is None:
                fail("ticket_not_found")
            elif actual != d["work_status"]:
                fail("status_mismatch")

    return VerifyResult(not failures, failures)
