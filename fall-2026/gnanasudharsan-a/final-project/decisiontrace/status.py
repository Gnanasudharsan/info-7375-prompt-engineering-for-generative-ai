"""The independent status check: a ticket's own top-level 'Status:' line, read
with a regex. No model is involved, so a model's claim about work status can be
compared against it (packet/pre-mortem.md, F1).
"""
import re

from .corpus import CorpusError, list_doc_ids, load_doc

STATUSES = ("open", "in_progress", "done", "cancelled")
TICKET_ID = re.compile(r"^[A-Z]+-\d+$")
# Only a line that STARTS with 'Status:' counts. Sub-task lines such as
# '- TRK-141 Table + IAM policy (Tom) — Done' never match.
_STATUS_LINE = re.compile(r"^Status:[ \t]*(.+?)[ \t]*$", re.M)


def find_ticket_doc(root, ticket_id):
    """The doc_id of '<YYYY-MM-DD>_ticket_<ID>', or None. Only ticket files count,
    so a note that merely mentions a ticket cannot stand in for it."""
    if not isinstance(ticket_id, str) or not TICKET_ID.match(ticket_id):
        return None
    pattern = re.compile(r"^\d{4}-\d{2}-\d{2}_ticket_" + re.escape(ticket_id) + r"$")
    matches = [d for d in list_doc_ids(root) if pattern.match(d)]
    return matches[0] if len(matches) == 1 else None


def _normalise(value):
    return re.sub(r"[\s\-]+", "_", value.strip().lower())


def ticket_status(root, ticket_id):
    """'open' | 'in_progress' | 'done' | 'cancelled', or None if the ticket is
    not found, unreadable, has no Status: line, or has an unrecognised value."""
    doc_id = find_ticket_doc(root, ticket_id)
    if doc_id is None:
        return None
    try:
        text = load_doc(root, doc_id)
    except CorpusError:
        return None
    m = _STATUS_LINE.search(text)
    if not m:
        return None
    value = _normalise(m.group(1))
    return value if value in STATUSES else None
