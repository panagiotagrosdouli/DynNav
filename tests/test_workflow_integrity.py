"""Every committed workflow must be readable YAML that defines triggers and jobs."""

from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

WORKFLOWS = sorted((Path(__file__).resolve().parents[1] / ".github/workflows").glob("*.y*ml"))


def test_workflows_are_present():
    assert WORKFLOWS


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.name)
def test_workflow_defines_triggers_and_jobs(path):
    document = yaml.safe_load(path.read_bytes().decode("utf-8"))
    assert isinstance(document, dict), "workflow is not a YAML mapping"
    # YAML 1.1 parses the bare key `on` as True.
    assert "on" in document or True in document, "workflow has no triggers"
    assert document.get("jobs"), "workflow has no jobs"
    # GitHub rejects the whole file, so no job runs, when hashFiles is used in a job-level condition.
    invalid = [name for name, job in document["jobs"].items() if "hashFiles" in str(job.get("if", ""))]
    assert not invalid, f"hashFiles is not allowed in job-level if: {invalid}"
