# Memory with a revision rule (Chapter 12)
File: state/memory.json. Writer: jobwatch/memory.py (lock file created O_EXCL, re-read version, temp file + atomic rename).

| version | written by | source of its facts | evidence |
|---|---|---|---|
| v0 → v1 | day 1, runs/20261130T172341Z-replay | **replayed** from my saved 2026-11-19 responses (saved/, sha256 verified) | state/diff_v0_v1.json: 899 added |
| v1 → v2 | day 2, runs/20261130T172844Z-live | **live**, fetched 2026-11-30 | state/diff_v1_v2.json: 71 added, 65 removed, 834 still present, 0 not_observed |

- **Every remembered fact is labeled** with `source` (replayed | live), `observed_at` and `run_id`. In v2: 905 facts `live` (seen today), 65 `replayed`: the removed postings keep their **last real sighting**, never relabeled as seen today.
- **Stale write rejected:** on a copy of the real v1 memory, a second writer built from the same old snapshot got `StaleWrite: memory.json is at version 2, this writer read version 1`, and the file was unchanged (evidence/stale_write_demo_*.txt); also tests/test_js4_memory_notes_checks.py.
- **Two-day diff:** state/diff_v1_v2.json (2026-11-19 replayed vs 2026-11-30 live).
- **Fresh is not true:** 5 postings (of the 65 removed; the other 60 rest on absence from the board list alone) memory v1 listed as live (observed 2026-11-19) returned HTTP 404 on 2026-11-30 from the per-posting API; v2 marks them removed (evidence/fresh_is_not_true_2026-11-30.txt).
- **CE1 held:** the deliberate 404 board's postings are never in `removed`; the S6 gate checked it on both runs.
- **A crash cannot corrupt memory:** the first live run crashed in S5 (runner bug) and memory stayed at v1, byte for byte (FRICTIONAL.md).

**Labeling:** day 1 is a **seeded** run in the assignment's sense — a run against a saved earlier response (my real 2026-11-19 board responses), not a fetch on that day. In the code and the files it is labeled `replayed`; both words mean the same thing here.
**The state file's versions** are kept as files: state/versions/memory_v1.json and memory_v2.json (v1 recovered from commit 5055cf9c, unchanged).
