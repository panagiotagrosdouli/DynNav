"""Require the standalone Agent 05 monitor suite in canonical CI."""
import re
import subprocess
import sys
from pathlib import Path


def test_agent05_monitor_contract():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "discover",
         "-s", str(root / "apps" / "agent_monitor" / "tests"),
         "-p", "test_server.py", "-v"],
        cwd=root, capture_output=True, text=True, timeout=60, check=False,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    count = re.search(r"(?m)^Ran (\d+) tests? in ", output)
    assert count and int(count.group(1)) >= 6, output
    assert not re.search(
        r"(?m)^OK \(.*(?:skipped|expected failures|unexpected successes)=",
        output,
    ), output
