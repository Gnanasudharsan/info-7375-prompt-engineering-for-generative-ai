"""Tool permission policy, enforced in Python rather than in the prompt.

Phases: 'investigate' may call only the read tools; 'apply' may call only
register_append. Anything else is denied. Check order:
unknown_tool -> not_allowed_in_phase -> bad_args -> outside_corpus.
"""
from dataclasses import dataclass

from .corpus import CorpusError, check_contained
from .status import TICKET_ID


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str


def _is_str(v):
    return isinstance(v, str) and v != ""


def _is_k(v):
    return isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 20


# name -> {arg: validator}. Every listed arg is required and no other is allowed.
_SIGNATURES = {
    "search_docs": {"query": _is_str, "k": _is_k},
    "read_doc": {"doc_id": _is_str},
    "get_ticket_status": {"ticket": lambda v: isinstance(v, str) and bool(TICKET_ID.match(v))},
    "timeline": {"topic": _is_str},
    "register_append": {"proposal_id": _is_str},
}

PHASES = {
    "investigate": {"search_docs", "read_doc", "get_ticket_status", "timeline"},
    "apply": {"register_append"},
}


def check_tool_call(phase, name, args, root):
    if name not in _SIGNATURES:
        return PolicyDecision(False, "unknown_tool")
    if name not in PHASES.get(phase, set()):
        return PolicyDecision(False, "not_allowed_in_phase")
    sig = _SIGNATURES[name]
    if not isinstance(args, dict) or set(args) != set(sig):
        return PolicyDecision(False, "bad_args")
    if not all(check(args[key]) for key, check in sig.items()):
        return PolicyDecision(False, "bad_args")
    if name == "read_doc":
        try:
            check_contained(root, args["doc_id"])
        except CorpusError:
            return PolicyDecision(False, "outside_corpus")
    return PolicyDecision(True, "ok")
