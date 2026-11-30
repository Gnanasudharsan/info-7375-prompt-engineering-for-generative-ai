"""Regression: S5 liveness path in a LIVE run (runs/20261130T172529Z-live crashed with
"TypeError: s5_check.<locals>.record() got multiple values for argument 'result'").
The replay never reaches this path. No network: the transport is a fake callable and
the real UrllibTransport is replaced with one that refuses."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_js4  # noqa: E402
from jobwatch.policy import Policy  # noqa: E402
from jobwatch.transport import Response  # noqa: E402

BOARD = {"id": "greenhouse:anthropic", "ats": "greenhouse",
         "url": "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true"}
LIVE_ID, GONE_ID, REMOVED_ID = "111", "222", "333"
STATUS = {LIVE_ID: 200, GONE_ID: 404, REMOVED_ID: 404}


@pytest.fixture
def live_run(tmp_path, monkeypatch):
    def no_network(*a, **k):
        raise AssertionError("a test tried to build the real network transport")
    monkeypatch.setattr(run_js4, "UrllibTransport", no_network)
    monkeypatch.setattr(run_js4, "ROOT", tmp_path)           # run folder under tmp_path/runs
    run = run_js4.Run("live", Policy(tmp_path))
    run.budgets = {"max_requests": 40, "max_seconds": 300, "worker_b_seconds": 120,
                   "max_claude_calls": 10, "request_timeout": 30}
    run.write_json("raw/board.json", {"jobs": [{"id": int(i)} for i in (LIVE_ID, GONE_ID)]})
    return run


def fake_transport(calls):
    def transport(url, timeout):
        calls.append(url)
        pid = url.rsplit("/", 1)[1]
        return Response(status=STATUS[pid], body=json.dumps({"id": pid}).encode())
    return transport


def live_claim(pid):
    return {"id": f"{BOARD['id']}:{pid}:live", "type": "live", "value": "live",
            "trace": {"board": BOARD["id"], "posting_id": pid}}


def test_s5_live_liveness_200_pass_404_fail(live_run):
    calls = []
    summary = {"kept": [{"board": BOARD["id"], "posting_id": LIVE_ID, "rank": 1},
                        {"board": BOARD["id"], "posting_id": GONE_ID, "rank": 2}],
               "claims": [live_claim(LIVE_ID), live_claim(GONE_ID)]}
    results = {BOARD["id"]: {"ok": True, "raw_file": "raw/board.json"}}
    report = run_js4.s5_check(live_run, fake_transport(calls), [BOARD], results, summary, {}, [])

    by_id = {o["claim_id"]: o for o in report["results"]}
    ok, gone = by_id[live_claim(LIVE_ID)["id"]], by_id[live_claim(GONE_ID)["id"]]
    assert ok["result"] == "PASS" and ok["evidence"]["status"] == 200
    assert gone["result"] == "FAIL" and gone["evidence"]["status"] == 404
    assert "checked_at" in ok["evidence"]                   # used by S6 observations_for
    assert calls == [f"https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/{p}"
                     for p in (LIVE_ID, GONE_ID)]
    assert report["tally"] == {"PASS": 1, "FAIL": 1}
    assert live_run.requests_used == 2 and live_run.steps["S5"]["status"] == "ok"


def test_s5_live_removal_404_confirms(live_run):
    summary = {"kept": [], "claims": []}
    results = {BOARD["id"]: {"ok": True, "raw_file": "raw/board.json"}}
    report = run_js4.s5_check(live_run, fake_transport([]), [BOARD], results, summary, {},
                              [f"{BOARD['id']}:{REMOVED_ID}"])
    (o,) = report["results"]
    assert o["type"] == "removed" and o["result"] == "PASS" and o["evidence"]["status"] == 404
