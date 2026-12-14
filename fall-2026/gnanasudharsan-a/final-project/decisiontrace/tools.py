"""The agent's read-only tools. Each reads the corpus and changes nothing.

READ_TOOLS is the complete set the loop can execute. There is no write, send,
network, shell or delete tool, and register_append is deliberately not here.
"""
from .corpus import CorpusError, doc_date, list_doc_ids, load_doc
from .status import ticket_status


def _readable_docs(root):
    """(doc_id, text) for every labeled, contained document. Refused documents are skipped."""
    for doc_id in list_doc_ids(root):
        try:
            yield doc_id, load_doc(root, doc_id)
        except CorpusError:
            continue


def search_docs(root, query, k=5):
    """Up to k doc_ids ranked by how often the query occurs (case ignored).
    Documents that never mention it are not returned. Ties break by doc_id."""
    q = query.lower()
    scored = [(text.lower().count(q), doc_id) for doc_id, text in _readable_docs(root)]
    scored = [(score, doc_id) for score, doc_id in scored if score > 0]
    scored.sort(key=lambda s: (-s[0], s[1]))
    return [doc_id for _, doc_id in scored[:k]]


def read_doc(root, doc_id):
    return load_doc(root, doc_id)


def get_ticket_status(root, ticket):
    return {"ticket": ticket, "status": ticket_status(root, ticket)}


def timeline(root, topic):
    """Every document that mentions topic, as {doc_id, date}, sorted by date then doc_id."""
    t = topic.lower()
    items = [
        {"doc_id": doc_id, "date": doc_date(doc_id)}
        for doc_id, text in _readable_docs(root)
        if t in text.lower()
    ]
    items.sort(key=lambda i: (i["date"] or "", i["doc_id"]))
    return items


READ_TOOLS = {
    "search_docs": search_docs,
    "read_doc": read_doc,
    "get_ticket_status": get_ticket_status,
    "timeline": timeline,
}
