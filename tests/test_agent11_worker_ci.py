"""Run the standalone Agent 11 worker suite in the canonical pytest gate."""
import re
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.skipif(sys.version_info < (3, 11), reason="Agent 11 worker requires Python 3.11+")
def test_agent11_worker_contract():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(root / "tools"),
         "-p", "test_agent11_orchestrator_worker.py", "-v"],
        cwd=root, capture_output=True, text=True, timeout=60, check=False,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    count = re.search(r"(?m)^Ran (\d+) tests? in ", output)
    assert count and int(count.group(1)) >= 19, output
    assert not re.search(r"(?m)^OK \(.*(?:skipped|expected failures|unexpected successes)=", output), output
