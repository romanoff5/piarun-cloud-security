"""Tests in several processes: every test runs once, and a lost one, a failure or a warning is not hidden."""
import copy
import xml.etree.ElementTree as ET

import pytest

from tools.ci import Pipeline
from tools.ci_shards import DIVISIBLE, SECONDS, SHARDS, merge, print_slowest, run_tests, select, unit_of


TESTS = ([f'tests/test_{name}.py::test_{number}' for name in 'abcdefgh' for number in range(5)]
         + [f'{DIVISIBLE[0]}::test_refused[{number}]' for number in range(9)])


def results(total=3, tests=TESTS):
    """What the processes leave behind if everything passes."""
    manifests, suites = [], []
    for number in range(1, total + 1):
        shard = select(tests, f'{number}/{total}')
        suite = ET.Element('testsuites')
        for nodeid in shard['selected']:
            ET.SubElement(suite, 'testcase', file=nodeid.split('::')[0], name=nodeid.split('::')[1], time='1.5')
        suites.append(suite)
        manifests.append({'exitstatus': 0, 'warnings': {}, 'untested': {'aws': ['one']}, 'shard': shard, 'cases': [
            {'key': 'case', 'fixture_status': 'valid', 'test_status': 'verified' if number == 1 else 'not_run'}]})
    return manifests, suites


@pytest.mark.parametrize('total', [1, 2, 4, 60])
def test_every_test_is_in_exactly_one_shard(total):
    parts = [select(TESTS, f'{number}/{total}')['selected'] for number in range(1, total + 1)]
    assert sorted(sum(parts, [])) == sorted(TESTS)


def test_a_file_stays_whole_unless_it_is_divisible():
    parts = [{unit_of(nodeid) for nodeid in select(TESTS, f'{number}/4')['selected']} for number in range(1, 5)]
    assert all(not one & other for one in parts for other in parts if one is not other)
    assert sum(any(DIVISIBLE[0] in unit for unit in part) for part in parts) > 1


def test_the_order_of_the_collection_means_nothing():
    assert sorted(select(TESTS, '2/3')['selected']) == sorted(select(TESTS[::-1], '2/3')['selected'])


@pytest.mark.parametrize('shard', ['0/4', '5/4', '-1/4', 'x/4', '1'])
def test_an_unknown_shard_is_refused(shard):
    with pytest.raises(ValueError):
        select(TESTS, shard)


def test_a_repeated_name_is_refused():
    with pytest.raises(ValueError, match='same name'):
        select(TESTS + TESTS[:1], '1/2')


def test_merged_results_are_those_of_one_process():
    junit, manifest = merge(*results())
    assert len(list(ET.fromstring(junit).iter('testcase'))) == len(TESTS)
    assert manifest == {'exitstatus': 0, 'warnings': {}, 'untested': {'aws': ['one']},
                        'cases': [{'key': 'case', 'fixture_status': 'valid', 'test_status': 'verified'}]}


def lose_a_shard(manifests, suites):
    del manifests[1], suites[1]


def lose_a_selection(manifests, suites):
    manifests[1]['shard']['selected'].pop()


def repeat_a_test(manifests, suites):
    manifests[1]['shard']['selected'][0] = manifests[0]['shard']['selected'][0]


def lose_a_result(manifests, suites):
    suites[1].remove(suites[1][0])


def collect_other_tests(manifests, suites):
    manifests[1]['shard']['digest'] = 'other'


def see_other_fixtures(manifests, suites):
    manifests[1]['cases'][0]['fixture_status'] = 'missing'


@pytest.mark.parametrize('damage', [lose_a_shard, lose_a_selection, repeat_a_test, lose_a_result, collect_other_tests,
                                    see_other_fixtures])
def test_incomplete_results_are_refused(damage):
    manifests, suites = copy.deepcopy(results())
    damage(manifests, suites)
    with pytest.raises(AssertionError):
        merge(manifests, suites)


def test_a_failure_and_a_warning_of_one_shard_arrive():
    manifests, suites = results()
    manifests[2].update(exitstatus=1, warnings={'a.py:UserWarning': 2})
    manifests[1]['warnings'] = {'a.py:UserWarning': 1}
    manifests[2]['cases'][0]['test_status'] = 'failed'
    _, manifest = merge(manifests, suites)
    assert manifest['exitstatus'] == 1 and manifest['warnings'] == {'a.py:UserWarning': 3}
    assert manifest['cases'][0]['test_status'] == 'failed'


def test_a_failed_shard_fails_the_gate_after_all_ran(tmp_path, capfdbinary):
    pipeline, started = Pipeline(tmp_path, 'tests'), []

    def run(command, cwd, stdout, stderr):
        shard = next(argument for argument in command if argument.startswith('--shard='))
        started.append(shard)
        stdout.write(b'output of ' + shard.encode())
        if shard.startswith('--shard=2'):
            raise ValueError('synthetic failure')

    pipeline.run = run
    with pytest.raises(RuntimeError, match='shard 2'):
        run_tests(pipeline, 'python', tmp_path)
    assert sorted(started) == [f'--shard={number}/{SHARDS}' for number in range(1, SHARDS + 1)]
    assert b'output of --shard=2' in capfdbinary.readouterr().out


def test_the_slowest_files_are_shown(capsys):
    print_slowest(results()[1], least=8)
    shown = capsys.readouterr().out
    assert f'13.5 s  {DIVISIBLE[0]}' in shown and 'test_a.py' not in shown


def test_measured_files_exist(pytestconfig):
    assert [unit for unit in SECONDS if not (pytestconfig.rootpath / unit.split('::')[0]).is_file()] == []
