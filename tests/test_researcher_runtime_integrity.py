"""Cross-layer protocol, execution and artifact regression contracts."""
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dynnav.experiments import end_to_end_evaluation as e2e
from dynnav.experiments.multiseed_evaluation import TrialRecord
from dynnav.researcher.api import create_app
from dynnav.researcher.models import AnalysisPlan, ExperimentSpecification, default_planners
from dynnav.researcher.orchestrator import ExperimentService


def spec():
    planner = default_planners()[0].model_copy(update={"step_cost": 2.5})
    return ExperimentSpecification(
        title="Runtime contract check",
        research_question="Does the runtime preserve the declared planner configuration?",
        hypotheses=["The configured parameters reach the planner."],
        seeds=[7],
        planners=[planner],
        analysis_plan=AnalysisPlan(bootstrap_resamples=100),
    )


def test_step_cost_reaches_native_planner(monkeypatch):
    original = e2e.recoverability_astar
    seen = []

    def spy(*args, **kwargs):
        seen.append(kwargs["config"].step_cost)
        return original(*args, **kwargs)

    monkeypatch.setattr(e2e, "recoverability_astar", spy)
    record = e2e.make_runner()(7, "shortest", {"step_cost": 2.5})
    assert record.success
    assert seen == [2.5]


def test_orchestrator_passes_step_cost_and_rejects_mismatched_identity(tmp_path):
    seen = []

    def factory(config):
        def runner(seed, method, parameters):
            seen.append(parameters["step_cost"])
            row = e2e.make_runner(config)(seed, method, parameters)
            return replace(row, seed=seed+1)
        return runner

    service = ExperimentService(tmp_path, runner_factory=factory)
    try:
        result = service.run_sync(spec())
        assert seen == [2.5]
        assert result.evidence_status == "failed"
        assert result.completed_runs == 0 and result.failed_runs == 1
        assert result.summary is None
    finally:
        service.close()


def test_undefined_metrics_do_not_break_completed_report(tmp_path):
    def factory(_config):
        def runner(seed, method, parameters):
            return TrialRecord(seed, method, False, False, 0., 1., 0.,
                               float("inf"), float("inf"), 0., True)
        return runner

    service = ExperimentService(tmp_path, runner_factory=factory)
    try:
        result = service.run_sync(spec())
        assert result.evidence_status == "completed"
        assert result.summary["shortest"]["cumulative_risk"]["summary"] is None
        report = service.get_artifact_path(result.experiment_id, "report.md").read_text()
        assert "undefined mean" in report and "1-planner comparison" in report
    finally:
        service.close()


def test_artifact_tampering_is_rejected_by_api(tmp_path):
    service = ExperimentService(tmp_path)
    try:
        status = service.register(spec())
        artifact = next(a for a in status.artifacts if a.filename == "config.json")
        client = TestClient(create_app(service))
        assert client.get(artifact.download_url).status_code == 200
        path = tmp_path / status.experiment_id / artifact.filename
        raw = path.read_bytes()
        path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
        assert client.get(artifact.download_url).status_code == 409
    finally:
        service.close()


def test_configuration_and_status_are_detached(tmp_path):
    service = ExperimentService(tmp_path)
    try:
        status = service.register(spec())
        status.artifacts[0].sha256 = "tampered"
        status.events[0].message = "tampered"
        config = service.get_specification(status.experiment_id)
        config.seeds.append(123)
        again = service.get_status(status.experiment_id)
        assert again.artifacts[0].sha256 != "tampered"
        assert again.events[0].message != "tampered"
        assert service.get_specification(status.experiment_id).seeds == [7]
    finally:
        service.close()


@pytest.mark.parametrize(
    ("dynnav", "render", "expected"),
    [
        ("a" * 40, "b" * 40, "a" * 40),
        ("", "B" * 40, "b" * 40),
        ("main", "", "unavailable"),
    ],
)
def test_revision_comes_from_the_image_when_there_is_no_checkout(tmp_path, monkeypatch, dynnav, render, expected):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    monkeypatch.setenv("DYNNAV_GIT_COMMIT", dynnav)
    monkeypatch.setenv("RENDER_GIT_COMMIT", render)
    service = ExperimentService(artifact_root=tmp_path / "artifacts", repository_root=tmp_path)
    assert service._git_state() == (expected, None)


def test_healthcheck_instructions_are_valid_dockerfile_syntax():
    """``CMD-SHELL`` belongs to Compose; in a Dockerfile it stops the build."""
    root = Path(__file__).resolve().parents[1]
    for path in root.glob("Dockerfile*"):
        lines = path.read_text(encoding="utf-8").replace("\\\n", " ").splitlines()
        for line in lines:
            if line.startswith("HEALTHCHECK"):
                words = [word for word in line.split()[1:] if not word.startswith("--")]
                assert words[0] in {"CMD", "NONE"}, f"{path.name}: {line}"
