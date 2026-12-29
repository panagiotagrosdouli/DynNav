import json

import pytest

from check_ros2_realdata_commissioning import REQUIRED, digest, inspect_manifest, validate_plan


def manifest(folder, stage, cid='C06'):
    m = dict(contribution=cid, stage=stage, git_commit='a'*40, run_id='fixture',
             executed_at='fixture', command='fixture', ros_distro='jazzy', platform='fixture',
             dataset_name='fixture', source_uri='fixture', license_or_access_terms='fixture',
             split_policy='fixture', robot_id='fixture', actuation_scope='passive', artifacts=[])
    for role in REQUIRED[stage]:
        p = folder / role
        p.write_text('fixture')
        m['artifacts'].append(dict(path=role, role=role, sha256=digest(p)))
    return m


def write(folder, m):
    (folder/'manifest.json').write_text(json.dumps(m))


@pytest.mark.parametrize('stage', list(REQUIRED))
def test_presence_does_not_certify(tmp_path, stage):
    assert inspect_manifest(tmp_path, 'C06', stage)['status'] == 'MISSING'
    m = manifest(tmp_path, stage)
    write(tmp_path, m)
    assert inspect_manifest(tmp_path, 'C06', stage)['status'] == 'ARTIFACTS_CHECKED_REVIEW_REQUIRED'
    (tmp_path/m['artifacts'][0]['path']).write_text('tampered')
    assert inspect_manifest(tmp_path, 'C06', stage)['status'] == 'INVALID'


def test_missing_role(tmp_path):
    m = manifest(tmp_path, 'gazebo')
    m['artifacts'].pop()
    write(tmp_path, m)
    assert inspect_manifest(tmp_path, 'C06', 'gazebo')['status'] == 'INVALID'


def test_no_physical_attack(tmp_path):
    m = manifest(tmp_path, 'physical_robot', 'C25')
    m['actuation_scope'] = 'supervised_motion'
    write(tmp_path, m)
    assert inspect_manifest(tmp_path, 'C25', 'physical_robot')['status'] == 'INVALID'


def test_plan_unique_namespaces(tmp_path):
    rows = [dict(id=f'C{i:02}', namespace=f'/c{i}', target_package=f'c{i}',
                 output_topic=f'/c{i}/out', directory='.', input_topics=['/in'],
                 primary_metrics=['m'], dataset_target='fixture') for i in range(1, 27)]
    assert len(validate_plan({'contributions': rows}, tmp_path)) == 26
    rows[1]['namespace'] = rows[0]['namespace']
    with pytest.raises(ValueError):
        validate_plan({'contributions': rows}, tmp_path)
