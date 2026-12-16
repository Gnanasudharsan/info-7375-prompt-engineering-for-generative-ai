"""The agent's read-only tools. Each reads the corpus and changes nothing.

READ_TOOLS is the complete set the loop can execute. There is no write, send,
network, shell or delete tool, and register_append is deliberately not here.

Matching (Contract 4, R3) is by words, never by substring. A token is a
lowercase run of letters/digits, joined by inner hyphens (so "TRK-140" and
"follow-the-sun" stay one token), at least 2 characters, and not a stopword.
"""
import re
from collections import Counter

from .corpus import CorpusError, doc_date, list_doc_ids, load_doc
from .status import ticket_status

_TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
STOPWORDS = frozenset(
    "the of and or an is are was were be what which who how when where does did do "
    "to in on for at by with from as that this it its has have".split()
)


def tokens(text):
    """The text's tokens in order (stopwords and 1-character tokens dropped)."""
    return [t for t in _TOKEN.findall(text.lower()) if len(t) >= 2 and t not in STOPWORDS]


def _readable_docs(root):
    """(doc_id, text) for every labeled, contained document. Refused documents are skipped."""
    for doc_id in list_doc_ids(root):
        try:
            yield doc_id, load_doc(root, doc_id)
        except CorpusError:
            continue


def search_docs(root, query, k=5):
    """Up to k doc_ids containing ANY query token, ranked by number of distinct
    query tokens present, then total occurrences, then doc_id. All-stopword query -> []."""
    wanted = set(tokens(query))
    if not wanted:
        return []
    scored = []
    for doc_id, text in _readable_docs(root):
        counts = Counter(tokens(text))
        distinct = sum(1 for t in wanted if counts[t])
        if distinct:
            scored.append((-distinct, -sum(counts[t] for t in wanted), doc_id))
    scored.sort()
    return [doc_id for _, _, doc_id in scored[:k]]


def read_doc(root, doc_id):
    return load_doc(root, doc_id)


def get_ticket_status(root, ticket):
    return {"ticket": ticket, "status": ticket_status(root, ticket)}


def timeline(root, topic):
    """Every document containing ALL topic tokens, as {doc_id, date}, sorted by
    date then doc_id. All-stopword topic -> []."""
    wanted = set(tokens(topic))
    if not wanted:
        return []
    items = [
        {"doc_id": doc_id, "date": doc_date(doc_id)}
        for doc_id, text in _readable_docs(root)
        if wanted <= set(tokens(text))
    ]
    items.sort(key=lambda i: (i["date"] or "", i["doc_id"]))
    return items


READ_TOOLS = {
    "search_docs": search_docs,
    "read_doc": read_doc,
    "get_ticket_status": get_ticket_status,
    "timeline": timeline,
}
