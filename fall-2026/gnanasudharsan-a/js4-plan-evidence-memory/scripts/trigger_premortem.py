"""PREMORTEM.md Prediction 1 trigger: a lost update.

    python scripts/trigger_premortem.py [--trials N]

Copies state/memory.json into a new temp folder (the real file is only read, and its
sha256 is recorded before and after). Per trial, two writer PROCESSES each load the
copy (same snapshot, same version v), wait at a barrier, then each builds v+1 and calls
memory.write(copy, ..., expected_version=v) at the same moment:

    writer A re-observes every board of the snapshot as succeeded (postings unchanged)
    writer B observes every board as failed (all postings -> not_observed)

so the final file shows whose write survived. Predicted: exactly one writer "wrote",
the other got StaleWrite or LockHeld, and the copy equals the winner's bytes.
Both "wrote" = a lost update (the prediction's failure). Nothing is retried.
Records every outcome to evidence/premortem_p1_<UTC stamp>.json. The temp folder is
kept (not deleted) so it can be inspected; its path is in the evidence file.
"""
import argparse
import hashlib
import json
import multiprocessing as mp
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from jobwatch import memory  # noqa: E402

SOURCE = ROOT / "state" / "memory.json"


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def writer(name: str, path: str, barrier, queue) -> None:
    path = Path(path)
    out = {"writer": name}
    try:
        snapshot, v = memory.load(path)
        out["read_version"] = v
        boards = sorted({p["board"] for p in snapshot["postings"].values()})
        if name == "A":
            obs = {b: {"ok": True, "postings": {
                p["posting_id"]: {k: p[k] for k in ("title", "location") if k in p}
                for p in snapshot["postings"].values() if p["board"] == b and p["status"] != "removed"}}
                for b in boards}
        else:
            obs = {b: {"ok": False} for b in boards}
        last = snapshot.get("last_run") or {}
        meta = {"run_id": f"premortem-p1-writer-{name}",
                "observed_at": last.get("observed_at", "1970-01-01T00:00:00Z"),
                "source": last.get("source", "replayed")}  # same label as the snapshot it re-derives
        new, diff = memory.build_next(snapshot, obs, meta)
        out["intended_sha256"] = hashlib.sha256(memory.dumps(new).encode("utf-8")).hexdigest()
        out["intended_diff"] = {k: len(diff[k]) for k in memory.DIFF_KEYS}
        barrier.wait(timeout=30)
        out["t_write"] = time.time()
        try:
            out["new_version"] = memory.write(path, new, expected_version=v)
            out["outcome"] = "wrote"
        except memory.StaleWrite as exc:
            out.update(outcome="StaleWrite", detail=str(exc), found_version=exc.found_version)
        except memory.LockHeld as exc:
            out.update(outcome="LockHeld", detail=str(exc))
    except Exception as exc:  # recorded, never hidden
        out.update(outcome="error", detail=f"{type(exc).__name__}: {exc}")
    queue.put(out)


def trial(n: int, workdir: Path) -> dict:
    folder = workdir / f"trial{n}"
    folder.mkdir()
    copy = folder / "memory.json"
    shutil.copyfile(SOURCE, copy)
    before = {"sha256": sha(copy), "version": memory.load(copy)[1]}
    ctx = mp.get_context("spawn")
    barrier, queue = ctx.Barrier(2), ctx.Queue()
    procs = [ctx.Process(target=writer, args=(name, str(copy), barrier, queue)) for name in ("A", "B")]
    for p in procs:
        p.start()
    outcomes = sorted((queue.get(timeout=120) for _ in procs), key=lambda o: o["writer"])
    for p in procs:
        p.join(timeout=60)
    after = {"sha256": sha(copy), "version": memory.load(copy)[1],
             "lock_left_behind": memory.lock_path(copy).exists()}
    wrote = [o for o in outcomes if o.get("outcome") == "wrote"]
    if len(wrote) == 2:
        verdict = "LOST UPDATE: both writers wrote from the same snapshot"
    elif len(wrote) == 1 and after["sha256"] == wrote[0]["intended_sha256"] \
            and after["version"] == before["version"] + 1:
        loser = next(o for o in outcomes if o is not wrote[0])
        verdict = (f"as predicted: writer {wrote[0]['writer']} wrote v{after['version']}; "
                   f"writer {loser['writer']} got {loser.get('outcome')}; file equals the winner's bytes")
    else:
        verdict = "UNEXPECTED: see outcomes"
    return {"trial": n, "copy": str(copy), "before": before, "outcomes": outcomes,
            "after": after, "verdict": verdict}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=1)
    args = parser.parse_args(argv)
    if not SOURCE.is_file():
        print("state/memory.json does not exist yet; run scripts/run_js4.py --replay first",
              file=sys.stderr)
        return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    real_before = sha(SOURCE)
    workdir = Path(tempfile.mkdtemp(prefix="premortem-p1-"))
    trials = [trial(n, workdir) for n in range(1, args.trials + 1)]
    real_after = sha(SOURCE)
    record = {"prediction": "PREMORTEM.md Prediction 1 (lost update)", "run_at": stamp,
              "temp_folder": str(workdir), "kept_not_deleted": True,
              "real_memory_sha256_before": real_before, "real_memory_sha256_after": real_after,
              "real_memory_unchanged": real_before == real_after, "trials": trials}
    out = ROOT / "evidence" / f"premortem_p1_{stamp}.json"
    with open(out, "x", encoding="utf-8") as f:
        f.write(json.dumps(record, indent=2) + "\n")
    for t in trials:
        print(f"trial {t['trial']}: " + "; ".join(f"{o['writer']}={o.get('outcome')}" for o in t["outcomes"])
              + f" -> {t['verdict']}")
    print(f"real state/memory.json unchanged: {record['real_memory_unchanged']}")
    print(f"evidence={out}")
    return 0 if all(t["verdict"].startswith("as predicted") for t in trials) else 1


if __name__ == "__main__":
    raise SystemExit(main())
