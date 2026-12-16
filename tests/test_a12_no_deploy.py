from scripts.check_release_candidate import REQUIRED, evaluate

SHA = 'a' * 40


def receipt(deploy_conclusion):
    runs = {}
    jobs = {}
    for i, (workflow, names) in enumerate(REQUIRED.items(), 1):
        runs[workflow] = [dict(id=i, head_sha=SHA, event='workflow_dispatch', run_number=1,
                               run_attempt=1, status='completed', conclusion='success', html_url='https://github.com/example/repo/actions/runs/1')]
        jobs[i] = [dict(name=name, head_sha=SHA, status='completed', conclusion='success') for name in sorted(names)]
    i = runs['web-portal.yml'][0]['id']
    if deploy_conclusion is not None:
        jobs[i].append(dict(name='Deploy GitHub Pages', head_sha=SHA, status='completed', conclusion=deploy_conclusion))
    def fetch(path):
        base = path.split('?')[0]
        if '/workflows/' in base:
            rows = runs[base.split('/')[-2]]
            return dict(workflow_runs=rows, total_count=len(rows))
        rows = jobs[int(base.split('/runs/')[1].split('/')[0])]
        return dict(jobs=rows, total_count=len(rows))
    return evaluate(fetch, SHA)


def test_successful_deployment_must_not_certify_non_deploy_validation():
    assert receipt('success')['passed'] is False


def test_skipped_deploy_can_pass():
    assert receipt('skipped')['passed'] is True
