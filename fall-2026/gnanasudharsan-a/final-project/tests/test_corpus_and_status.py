"""Contract: the corpus loader and the deterministic status reader.

ticket_status() is the INDEPENDENT check for the controlled failure: it reads
the ticket's own 'Status:' line with plain Python, never a model.
"""
import os

import pytest

from tests.conftest import EMAIL, RETRO, TRK140


def test_doc_date_comes_from_filename_prefix():
    from decisiontrace.corpus import doc_date

    assert doc_date(EMAIL) == "2026-05-20"


def test_load_doc_returns_text(corpus):
    from decisiontrace.corpus import load_doc

    assert "Status: In Progress" in load_doc(corpus, TRK140)


def test_missing_doc_raises_doc_not_found(corpus):
    from decisiontrace.corpus import CorpusError, load_doc

    with pytest.raises(CorpusError) as e:
        load_doc(corpus, "2026-01-01_does_not_exist")
    assert e.value.code == "doc_not_found"


@pytest.mark.parametrize("doc_id", ["../secrets", "/etc/hosts", "sub/../../x", "..\\x"])
def test_path_escape_raises_outside_corpus(corpus, doc_id):
    from decisiontrace.corpus import CorpusError, load_doc

    with pytest.raises(CorpusError) as e:
        load_doc(corpus, doc_id)
    assert e.value.code == "outside_corpus"


def test_symlink_pointing_outside_raises_outside_corpus(corpus, tmp_path):
    from decisiontrace.corpus import CorpusError, load_doc

    outside = tmp_path / "outside.txt"
    outside.write_text("[SYNTHETIC DOCUMENT]\nsecret\n")
    os.symlink(outside, corpus / "2026-07-01_evil.txt")
    with pytest.raises(CorpusError) as e:
        load_doc(corpus, "2026-07-01_evil")
    assert e.value.code == "outside_corpus"


def test_unlabeled_document_is_refused(corpus):
    """Data boundary in code: a document without a SYNTHETIC label is 'unknown' and is not read."""
    from decisiontrace.corpus import CorpusError, load_doc

    (corpus / "2026-07-02_unlabeled.txt").write_text("Real-looking note with no label.\n")
    with pytest.raises(CorpusError) as e:
        load_doc(corpus, "2026-07-02_unlabeled")
    assert e.value.code == "unlabeled_source"


def test_doc_sha256_changes_when_doc_changes(corpus):
    from decisiontrace.corpus import doc_sha256

    before = doc_sha256(corpus, EMAIL)
    with open(corpus / f"{EMAIL}.txt", "a") as f:
        f.write("\nedited\n")
    assert doc_sha256(corpus, EMAIL) != before


def test_ticket_status_reads_top_level_status_line(corpus):
    from decisiontrace.status import ticket_status

    assert ticket_status(corpus, "TRK-140") == "in_progress"
    assert ticket_status(corpus, "TRK-112") == "done"


def test_ticket_status_ignores_subtask_lines(corpus):
    """TRK-140 lists sub-tasks marked '— Done'; only the ticket's own Status: line counts."""
    from decisiontrace.status import ticket_status

    assert ticket_status(corpus, "TRK-140") != "done"


def test_ticket_status_unknown_ticket_is_none(corpus):
    from decisiontrace.status import ticket_status

    assert ticket_status(corpus, "TRK-999") is None


def test_search_docs_finds_relevant_and_skips_unrelated(corpus):
    from decisiontrace.tools import search_docs

    hits = search_docs(corpus, "DynamoDB", k=10)
    assert TRK140 in hits and EMAIL in hits
    assert RETRO not in hits


def test_search_docs_respects_k(corpus):
    from decisiontrace.tools import search_docs

    assert len(search_docs(corpus, "DynamoDB", k=2)) <= 2


def test_timeline_is_sorted_by_date(corpus):
    from decisiontrace.tools import timeline

    dates = [item["date"] for item in timeline(corpus, "PostgreSQL")]
    assert dates == sorted(dates) and len(dates) >= 3
