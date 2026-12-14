"""Shared fixtures for the DecisionTrace contract tests.

These tests were written BEFORE any implementation exists (the gate, Chapter 15).
Every test works on a temporary copy of tests/fixtures/corpus, so no test can
change the real corpus. No test uses the network or a real model.
"""
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pytest

FIXTURE_CORPUS = Path(__file__).parent / "fixtures" / "corpus"

TRK140 = "2026-06-01_ticket_TRK-140"
TRK112 = "2026-03-10_ticket_TRK-112"
EMAIL = "2026-05-20_email"
MAY_NOTES = "2026-05-18_meeting_notes"
MARCH_NOTES = "2026-03-02_meeting_notes"
RETRO = "2026-06-15_retro"


@pytest.fixture
def corpus(tmp_path):
    root = tmp_path / "corpus"
    shutil.copytree(FIXTURE_CORPUS, root)
    return root


@pytest.fixture
def config():
    return {
        "approver": "gnanasudharsan",
        "approval_expiry_hours": 24,
        "budget": {"max_steps": 8, "max_retries": 1},
    }


@pytest.fixture
def now():
    return datetime(2026, 12, 10, 18, 0, tzinfo=timezone.utc)


def good_answer():
    """A correct, verifiable answer to 'Which database does the tracking service use?'"""
    return {
        "question": "Which database does the tracking service use, and where does that stand?",
        "abstain": False,
        "decision": {
            "summary": "Moving from PostgreSQL to DynamoDB; the migration is not finished.",
            "work_status": "in_progress",
            "ticket": "TRK-140",
        },
        "claims": [
            {
                "text": "The March PostgreSQL decision was reversed in May.",
                "doc_id": MAY_NOTES,
                "quote": "We are reversing the March decision.",
                "date": "2026-05-18",
            },
            {
                # The quote spans a line break in the source; verification
                # collapses whitespace, so this single-spaced quote must match.
                "text": "Daniel Achebe approved the switch.",
                "doc_id": EMAIL,
                "quote": "I'm approving the switch of the Shipment Tracking Service from PostgreSQL to DynamoDB",
                "date": "2026-05-20",
            },
        ],
    }


def abstain_answer():
    return {
        "question": "What budget was approved for the migration?",
        "abstain": True,
        "decision": None,
        "claims": [],
    }
