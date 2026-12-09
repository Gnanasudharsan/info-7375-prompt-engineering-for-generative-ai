"""REGISTER pause switch: a STOP file in the project root makes run_js4.py refuse at S1 (exit 3), before any network."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
_REAL_RUN = subprocess.run   # conftest blocks subprocess.run in tests; this test must start the real runner

def test_stop_file_refuses_the_run_before_network():
    stop = ROOT / "STOP"
    assert not stop.exists(), "remove the STOP file before running the suite"
    runs = ROOT / "runs"; before = set(runs.iterdir()) if runs.exists() else set()
    stop.write_text("paused for test")
    try:
        p = _REAL_RUN([sys.executable, "scripts/run_js4.py", "--live", "--skip-worker-b"], cwd=ROOT, capture_output=True, text=True, timeout=60)
        assert p.returncode == 3 and "STOP" in (p.stdout + p.stderr)
    finally:
        stop.unlink()
        import shutil   # remove only the refused-run folders this test created (they hold a trace and report, no fetched data)
        for d in (set(runs.iterdir()) if runs.exists() else set()) - before:
            shutil.rmtree(d)
