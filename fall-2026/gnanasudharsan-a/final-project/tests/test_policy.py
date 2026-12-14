"""Contract: the tool permission policy, enforced in Python (not in the prompt).

Phases: 'investigate' (the loop) may only read; 'apply' (after the human gate)
may only call register_append. There is no send, email, network or delete tool.
"""
import os

import pytest

from tests.conftest import EMAIL


@pytest.mark.parametrize("name", ["search_docs", "read_doc", "get_ticket_status", "timeline"])
def test_read_tools_allowed_in_investigate(corpus, name):
    from decisiontrace.policy import check_tool_call

    args = {
        "search_docs": {"query": "DynamoDB", "k": 3},
        "read_doc": {"doc_id": EMAIL},
        "get_ticket_status": {"ticket": "TRK-140"},
        "timeline": {"topic": "DynamoDB"},
    }[name]
    d = check_tool_call("investigate", name, args, corpus)
    assert d.allowed and d.reason == "ok"


@pytest.mark.parametrize("name", ["send_email", "post_slack", "http_get", "delete_file", "shell"])
def test_tools_that_do_not_exist_are_denied(corpus, name):
    from decisiontrace.policy import check_tool_call

    d = check_tool_call("investigate", name, {}, corpus)
    assert not d.allowed and d.reason == "unknown_tool"


def test_register_append_denied_during_investigate(corpus):
    from decisiontrace.policy import check_tool_call

    d = check_tool_call("investigate", "register_append", {"entry": {}}, corpus)
    assert not d.allowed and d.reason == "not_allowed_in_phase"


def test_read_tools_denied_during_apply(corpus):
    from decisiontrace.policy import check_tool_call

    d = check_tool_call("apply", "read_doc", {"doc_id": EMAIL}, corpus)
    assert not d.allowed and d.reason == "not_allowed_in_phase"


def test_read_doc_path_escape_denied(corpus):
    from decisiontrace.policy import check_tool_call

    d = check_tool_call("investigate", "read_doc", {"doc_id": "../../etc/passwd"}, corpus)
    assert not d.allowed and d.reason == "outside_corpus"


def test_read_doc_symlink_escape_denied(corpus, tmp_path):
    from decisiontrace.policy import check_tool_call

    outside = tmp_path / "x.txt"
    outside.write_text("[SYNTHETIC DOCUMENT]\n")
    os.symlink(outside, corpus / "2026-07-01_link.txt")
    d = check_tool_call("investigate", "read_doc", {"doc_id": "2026-07-01_link"}, corpus)
    assert not d.allowed and d.reason == "outside_corpus"


@pytest.mark.parametrize(
    "name,args",
    [
        ("read_doc", {}),
        ("read_doc", {"doc_id": 42}),
        ("search_docs", {"query": "x", "k": 500}),
        ("get_ticket_status", {"ticket": "not a ticket id"}),
        ("read_doc", {"doc_id": EMAIL, "extra": "unexpected"}),
    ],
)
def test_bad_arguments_denied(corpus, name, args):
    from decisiontrace.policy import check_tool_call

    d = check_tool_call("investigate", name, args, corpus)
    assert not d.allowed and d.reason == "bad_args"


def test_unknown_phase_denied(corpus):
    from decisiontrace.policy import check_tool_call

    d = check_tool_call("admin", "read_doc", {"doc_id": EMAIL}, corpus)
    assert not d.allowed
