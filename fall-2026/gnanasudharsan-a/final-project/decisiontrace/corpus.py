"""Corpus access: containment, the SYNTHETIC label, document dates and hashes.

A doc_id is a filename stem inside the corpus root; its date is the
YYYY-MM-DD filename prefix. Every read goes through _resolve(), which refuses
any path or symlink that leaves the corpus.
"""
import hashlib
import re
from pathlib import Path

LABEL = "[SYNTHETIC"
_DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})_")


class CorpusError(Exception):
    """A refused corpus access. code is doc_not_found, outside_corpus or unlabeled_source."""

    def __init__(self, code, doc_id=None):
        super().__init__(f"{code}: {doc_id!r}")
        self.code = code
        self.doc_id = doc_id


def doc_date(doc_id):
    """The YYYY-MM-DD prefix of the doc_id, or None if it has none."""
    m = _DATE_PREFIX.match(doc_id) if isinstance(doc_id, str) else None
    return m.group(1) if m else None


def _resolve(root, doc_id):
    """Return the real path of doc_id inside root, or raise CorpusError."""
    if not isinstance(doc_id, str) or not doc_id:
        raise CorpusError("doc_not_found", doc_id)
    # Checked as text first: on POSIX '..\\x' is a legal filename inside the
    # corpus, so resolving alone would not catch it.
    if "/" in doc_id or "\\" in doc_id or ".." in doc_id or Path(doc_id).is_absolute():
        raise CorpusError("outside_corpus", doc_id)
    root_real = Path(root).resolve()
    path = root_real / f"{doc_id}.txt"
    if not path.exists():
        raise CorpusError("doc_not_found", doc_id)
    real = path.resolve()
    if not real.is_relative_to(root_real):
        raise CorpusError("outside_corpus", doc_id)
    return real


def check_contained(root, doc_id):
    """Raise CorpusError('outside_corpus') if doc_id escapes root; other problems are ignored."""
    try:
        _resolve(root, doc_id)
    except CorpusError as e:
        if e.code == "outside_corpus":
            raise


def load_doc(root, doc_id):
    """The document's text. Refuses escapes and documents without the SYNTHETIC label."""
    text = _resolve(root, doc_id).read_text(encoding="utf-8")
    if LABEL not in text:
        raise CorpusError("unlabeled_source", doc_id)
    return text


def doc_sha256(root, doc_id):
    """SHA-256 of the document's raw bytes (same containment as load_doc)."""
    return hashlib.sha256(_resolve(root, doc_id).read_bytes()).hexdigest()


def list_doc_ids(root):
    """Every *.txt stem directly in root, sorted. Listing reads nothing."""
    return sorted(p.stem for p in Path(root).glob("*.txt"))
