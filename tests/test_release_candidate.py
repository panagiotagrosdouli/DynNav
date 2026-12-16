"""Synthetic API receipts, not live release certification."""
import copy

import pytest

from scripts.check_release_candidate import REQUIRED, evaluate, pages

SHA = "a" * 40


def fixture():
    runs, jobs = {}, {}
    for i, (workflow, names) in enumerate(REQUIRED.items(), 1):
        runs[workflow] = [dict(id=i, head_sha=SHA, event="workflow_dispatch", run_number=1,
                               run_attempt=1, status="completed", conclusion="success",
                               html_url=f"https://github.com/example/repo/actions/runs/{i}")]
        jobs[i] = [dict(name=name, head_sha=SHA, status="completed", conclusion="success")
                   for name in sorted(names)]

    def fetch(path):
        base, _, query = path.partition("?")
        if "/workflows/" in base:
            rows = runs[base.split("/")[-2]]
            return dict(workflow_runs=rows, total_count=len(rows))
        rows = jobs[int(base.split("/runs/")[1].split("/")[0])]
        return dict(jobs=rows, total_count=len(rows))

    return runs, jobs, fetch


def test_all_required_jobs_at_exact_revision():
    _, _, fetch = fixture()
    assert evaluate(fetch, SHA)["passed"] is True


def test_missing_workflow_and_old_revision():
    runs, _, fetch = fixture()
    runs["paper-build.yml"][0]["head_sha"] = "b" * 40
    report = evaluate(fetch, SHA)
    assert not report["passed"]
    assert report["workflows"]["paper-build.yml"]["reason"] == "missing exact-SHA manual run"


def test_latest_pending_run_cannot_be_hidden_by_earlier_success():
    runs, _, fetch = fixture()
    latest = copy.deepcopy(runs["ci.yml"][0])
    latest.update(run_number=2, status="queued", conclusion=None)
    runs["ci.yml"].append(latest)
    assert not evaluate(fetch, SHA)["passed"]


def test_partial_dedicated_matrix_cannot_certify_release():
    runs, jobs, fetch = fixture()
    i = runs["dedicated-robot-nav2.yml"][0]["id"]
    jobs[i] = [j for j in jobs[i] if j["name"] != "simulation (C22, fixed_target)"]
    report = evaluate(fetch, SHA)
    assert not report["passed"]
    assert "simulation (C22, fixed_target)" in report["workflows"]["dedicated-robot-nav2.yml"]["missing_jobs"]


def test_wrong_revision_and_skipped_required_job():
    runs, jobs, fetch = fixture()
    i = runs["native-recorded-slam.yml"][0]["id"]
    jobs[i][0]["head_sha"] = "b" * 40
    jobs[i][1]["conclusion"] = "skipped"
    report = evaluate(fetch, SHA)
    assert not report["passed"]
    assert report["workflows"]["native-recorded-slam.yml"]["wrong_revision_jobs"]
    assert report["workflows"]["native-recorded-slam.yml"]["unsuccessful_jobs"]


def test_optional_pages_deploy_may_be_skipped():
    runs, jobs, fetch = fixture()
    i = runs["web-portal.yml"][0]["id"]
    jobs[i].append(dict(name="Deploy GitHub Pages", head_sha=SHA, status="completed", conclusion="skipped"))
    assert evaluate(fetch, SHA)["passed"]


def test_api_incomplete_pagination_fails_closed():
    with pytest.raises(ValueError, match="Incomplete pagination"):
        pages(lambda _: {"jobs": [], "total_count": 1}, "/jobs", "jobs")


def test_ref_name_is_not_a_candidate_sha():
    with pytest.raises(ValueError, match="40-character"):
        evaluate(lambda _: {}, "main")


def rerun_fixture(workflow):
    runs, jobs, fetch_original = fixture()
    run = runs[workflow][0]
    run["run_attempt"] = 2
    previous = jobs[run["id"]]
    latest = [copy.deepcopy(previous[0])]

    def fetch(path):
        base = path.split("?")[0]
        if f"/runs/{run['id']}/attempts/" in base:
            attempt = int(base.split("/attempts/")[1].split("/")[0])
            rows = {1: previous, 2: latest}[attempt]
            return dict(jobs=rows, total_count=len(rows))
        return fetch_original(path)

    return previous, latest, fetch


def test_partial_rerun_retains_previous_successes():
    previous, latest, fetch = rerun_fixture("ci.yml")
    previous[0]["conclusion"] = "failure"
    result = evaluate(fetch, SHA)
    assert result["passed"]
    row = result["workflows"]["ci.yml"]
    assert row["job_attempts"][latest[0]["name"]] == 2
    assert row["job_attempts"][previous[1]["name"]] == 1


def test_partial_rerun_cannot_hide_unrepaired_failure():
    previous, latest, fetch = rerun_fixture("ci.yml")
    previous[1]["conclusion"] = "failure"
    row = evaluate(fetch, SHA)["workflows"]["ci.yml"]
    assert not row["passed"]
    assert previous[1]["name"] in row["unsuccessful_jobs"]


def test_latest_job_failure_overrides_previous_success():
    previous, latest, fetch = rerun_fixture("ci.yml")
    latest[0]["conclusion"] = "failure"
    row = evaluate(fetch, SHA)["workflows"]["ci.yml"]
    assert not row["passed"]
    assert latest[0]["name"] in row["unsuccessful_jobs"]


def test_duplicate_name_in_previous_attempt_is_rejected():
    previous, latest, fetch = rerun_fixture("ci.yml")
    previous.append(copy.deepcopy(previous[0]))
    row = evaluate(fetch, SHA)["workflows"]["ci.yml"]
    assert not row["passed"] and row["duplicate_job_names"]


def test_wrong_revision_in_previous_attempt_is_rejected():
    previous, latest, fetch = rerun_fixture("ci.yml")
    previous[0]["head_sha"] = "b" * 40
    row = evaluate(fetch, SHA)["workflows"]["ci.yml"]
    assert not row["passed"] and previous[0]["name"] in row["wrong_revision_jobs"]


def test_prior_executed_deploy_cannot_be_hidden_by_skipped_rerun():
    previous, latest, fetch = rerun_fixture("web-portal.yml")
    deploy = dict(name="Deploy GitHub Pages", head_sha=SHA, status="completed", conclusion="success")
    previous.append(deploy)
    latest.append(dict(deploy, conclusion="skipped"))
    row = evaluate(fetch, SHA)["workflows"]["web-portal.yml"]
    assert not row["passed"] and row["unexpected_deploy_jobs"] == [deploy["name"]]


def test_empty_previous_attempt_fails_closed():
    previous, latest, fetch = rerun_fixture("ci.yml")
    latest[:] = copy.deepcopy(previous)
    previous.clear()
    with pytest.raises(ValueError, match="Empty job attempt"):
        evaluate(fetch, SHA)


def test_previous_attempt_incomplete_pagination_fails_closed():
    previous, latest, fetch = rerun_fixture("ci.yml")
    def incomplete(path):
        data = fetch(path)
        if "/runs/1/attempts/1/jobs?" in path:
            return dict(jobs=data["jobs"], total_count=len(data["jobs"])+1)
        return data
    with pytest.raises(ValueError, match="Incomplete pagination"):
        evaluate(incomplete, SHA)
