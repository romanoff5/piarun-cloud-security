"""Run the test suite in several pytest processes, and prove that together they ran every test once.

Each process collects all tests and keeps its own part (option --shard of conftest.py), so the offline guard and the checks of
the collection work as in a single process. A file stays in one process, because its tests may share expensive fixtures.
"""
from collections import Counter
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET


SHARDS = 4  # The hosted runners have four processors.
# Files whose tests are divided one by one.
DIVISIBLE = ('tests/contract/test_failures.py', 'tests/test_collection_record.py')
# Seconds on Windows with four processes; the log of each run shows new ones. They only balance the processes: a wrong or missing number costs time and never a test.
SECONDS = {
    'tests/contract/test_failures.py::test_each_refused_operation_leaves_a_gap[iam]': 62,
    'tests/contract/test_failures.py::test_each_refused_operation_leaves_a_gap[s3]': 55,
    'tests/contract/test_failures.py::test_each_refused_operation_leaves_a_gap[messaging]': 32,
    'tests/contract/test_failures.py::test_each_refused_operation_leaves_a_gap[network]': 22,
    'tests/contract/test_failures.py::test_each_refused_operation_leaves_a_gap[edge]': 14,
    'tests/contract/test_failures.py::test_each_refused_operation_leaves_a_gap[databases]': 12,
    'tests/contract/test_failures.py::test_each_refused_operation_leaves_a_gap[trails]': 7,
    'tests/test_evidence_record.py': 40,
    'tests/test_collection_record.py::test_collection_is_as_recorded[iam]': 25,
    'tests/test_collection_record.py::test_collection_is_as_recorded[s3]': 25,
    'tests/test_collection_record.py::test_collection_is_as_recorded[ec2]': 14,
    'tests/test_collection_record.py::test_collection_is_as_recorded[rds]': 14,
    'tests/test_collection_losses.py': 20,
    'tests/test_collection_speed.py': 14,
    'tests/test_scans_with_rules.py': 12,
    'tests/test_bridge_gaps.py': 37,
    'tests/contract/test_rules.py': 36,
    'tests/test_rule_comparison.py': 34,
    'tests/contract/test_optional_rules.py': 11,
    'tests/contract/test_mapping_accounts.py': 31,
    'tests/contract/test_budgets.py': 18,
    'tests/test_collection_gaps_arrive.py': 18,
    'tests/test_default_output.py': 16,
    'tests/contract/test_all_rule_files.py': 8,
    'tests/test_aws_preflight.py': 7,
    'tests/test_report_page_types.py': 20,
}


def unit_of(nodeid):
    """The smallest part that stays in one process."""
    path = nodeid.split('::', 1)[0]
    return nodeid if path in DIVISIBLE else path


def assign(nodeids, total):
    """The units of each process: the longest first, each to the process with the least work. The same for the same tests."""
    sizes = Counter(map(unit_of, nodeids))
    seconds = {unit: SECONDS.get(unit, 0.2 + 0.02 * size) for unit, size in sizes.items()}
    shards, loads = [set() for _ in range(total)], [0] * total
    for unit in sorted(seconds, key=lambda name: (-seconds[name], name)):
        least = loads.index(min(loads))
        shards[least].add(unit)
        loads[least] += seconds[unit]
    return shards


def select(nodeids, shard):
    """The tests of the process "2/4", and what merge() needs to notice a lost test."""
    number, total = map(int, shard.split('/'))
    if not 1 <= number <= total:
        raise ValueError('No such shard: ' + shard)
    if len(set(nodeids)) != len(nodeids):
        raise ValueError('Two tests have the same name')
    mine = assign(nodeids, total)[number - 1]
    return {'number': number, 'total': total, 'collected': len(nodeids),
            'digest': hashlib.sha256('\n'.join(sorted(nodeids)).encode('utf-8')).hexdigest(),
            'selected': [nodeid for nodeid in nodeids if unit_of(nodeid) in mine]}


def _check_complete(shards, suites):
    assert sorted(shard['number'] for shard in shards) == list(range(1, shards[0]['total'] + 1)), 'A shard is missing'
    assert len({(shard['total'], shard['collected'], shard['digest']) for shard in shards}) == 1, 'Shards saw other tests'
    selected = [nodeid for shard in shards for nodeid in shard['selected']]
    assert len(selected) == len(set(selected)) == shards[0]['collected'], 'Shards left out or repeated a test'
    for shard, suite in zip(shards, suites, strict=True):
        assert len(list(suite.iter('testcase'))) == len(shard['selected']), 'A selected test left no result'


def _merged_case(rows):
    """A rule case can be verified by tests in several processes. One failure decides."""
    assert len({(row['key'], row['fixture_status']) for row in rows}) == 1, 'Shards saw other fixtures'
    statuses = {row['test_status'] for row in rows}
    return {**rows[0], 'test_status': next((name for name in ('failed', 'verified') if name in statuses), 'not_run')}


def merge(manifests, suites):
    """One JUnit document and one manifest, as a single process would write them. Fails if a test is missing."""
    _check_complete([manifest['shard'] for manifest in manifests], suites)
    assert all(manifest['untested'] == manifests[0]['untested'] for manifest in manifests), 'Shards saw other manifests'
    whole = ET.Element('testsuites')
    whole.extend(suites)
    warnings = sum((Counter(manifest['warnings']) for manifest in manifests), Counter())
    return ET.tostring(whole), {
        'exitstatus': max(manifest['exitstatus'] for manifest in manifests), 'warnings': dict(warnings),
        'cases': [_merged_case(rows) for rows in zip(*(manifest['cases'] for manifest in manifests), strict=True)],
        'untested': manifests[0]['untested']}


def print_slowest(suites, least=3):
    """Where the time goes, to keep SECONDS up to date."""
    seconds = Counter()
    for number, suite in enumerate(suites, 1):
        cases = [(case.attrib['file'].replace('\\', '/'), float(case.attrib['time'])) for case in suite.iter('testcase')]
        print(f'Shard {number}: {len(cases)} tests, {sum(time for _, time in cases):.0f} s in tests')
        for path, time in cases:
            seconds[path] += time
    for path, time in seconds.most_common():
        if time >= least:
            print(f'{time:7.1f} s  {path}')
    sys.stdout.flush()


def _run_shard(pipeline, python, source, shard):
    name = 'shard-' + shard.split('/')[0]
    log = pipeline.root / (name + '.txt')
    try:
        with log.open('wb') as output:
            pipeline.run([python, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '--tb=short', '--show-capture=no',
                          '--shard=' + shard, '-o', 'junit_family=xunit1', f'--junitxml={pipeline.root / name}.xml',
                          f'--offline-manifest-report={pipeline.root / name}.json'],
                         cwd=source, stdout=output, stderr=subprocess.STDOUT)
    finally:  # One piece, so that the output of a failed test is not mixed with that of other processes.
        sys.stdout.flush()
        sys.stdout.buffer.write(b'\n--- shard ' + shard.encode() + b'\n' + log.read_bytes())
        sys.stdout.flush()


def run_tests(pipeline, python, source):
    """Run all shards, also if one fails. Returns the merged JUnit document and manifest."""
    pipeline.parallel([(f'shard {number}', lambda shard=f'{number}/{SHARDS}': _run_shard(pipeline, python, source, shard))
                       for number in range(1, SHARDS + 1)], max_workers=SHARDS)
    paths = [pipeline.root / f'shard-{number}' for number in range(1, SHARDS + 1)]
    suites = [ET.parse(f'{path}.xml').getroot() for path in paths]
    print_slowest(suites)
    return merge([json.loads(path.with_suffix('.json').read_text(encoding='utf-8')) for path in paths], suites)
