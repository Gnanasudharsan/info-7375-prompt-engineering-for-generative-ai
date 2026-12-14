# FRICTIONAL — honest log

> Write entries as things happen, with commit hashes. Never backfill invented struggle.

## 2026-12-10 — the gate before the build
- **Tried:** drafted the six pre-build documents and 74 contract tests with Claude chat, before any implementation exists. Ran `python -m pytest`: 59 failed, 15 errors, all `ModuleNotFoundError: No module named 'decisiontrace'` (expected).
- **Checked:** ▶ (what you read and verified yourself; for example, that every quote in `tests/conftest.py` appears in the fixture docs, and that the tests encode the behavior you want)
- **Changed from the draft:** ▶
- **Rejected from the draft:** ▶
- **Unresolved:** the model adapter, replay mode and CLI aren't specified or tested yet. Approval lines are still unsigned (JS5 A1).
- **Commit:** ▶ (hash)
