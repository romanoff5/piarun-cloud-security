"""The number of inherited lines only goes down. Tests may not start Git, so the reading of its objects is replaced."""
from pathlib import Path
import re

import pytest

from tools import ci, compare_rules, pci_git, pci_inherited_lines
from tools.pci_provenance import UPSTREAM
from tools.ratchet import inherited

ENGINE, IAM, OWN = 'ScoutSuite/core/rule.py', 'ScoutSuite/providers/aws/facade/iam.py', 'ScoutSuite/core/evidence/eks.py'
OLD = b'def f():\n    return 1\n\n\ndef g():\n    return 2\n'


@pytest.fixture
def upstream(monkeypatch):
    """An upstream revision with two files. Blame finds the lines that also exist in the file of the same name."""
    trees = {UPSTREAM: {ENGINE: OLD, IAM: OLD + b'x = 3\n'}}
    monkeypatch.setattr(pci_git, 'tree', lambda commit, **_: trees[commit])
    monkeypatch.setattr(pci_git, 'read_blobs', lambda blobs, **_: {blob: blob for blob in blobs})
    monkeypatch.setattr(pci_git, 'comparable_history', lambda old, new, environment, skip: ((old, new), environment))

    def blame(old, new, path, environment, common):
        lines = [line for line in trees[new][path].splitlines() if line.strip()]
        return sum(line in trees[old].get(path, b'').splitlines() for line in lines), len(lines)
    monkeypatch.setattr(pci_git, 'blame', blame)

    def count(**files):
        trees['now'] = {{'engine': ENGINE, 'iam': IAM, 'own': OWN}[name]: raw for name, raw in files.items()}
        return inherited.Upstream({}).count('now', [ENGINE, IAM, OWN])
    return count


def test_an_upstream_file_counts_whole_also_with_another_name_or_format(upstream):
    assert upstream(engine=OLD) == {ENGINE: 4}
    assert upstream(own=OLD) == {OWN: 4}
    assert upstream(engine=OLD.replace(b'    ', b'  ')) == {ENGINE: 4}
    assert upstream(own=OLD.replace(b'    ', b'  ')) == {OWN: 4}


def test_only_the_lines_that_are_left_count(upstream):
    assert upstream(engine=OLD + b'def repair():\n    return 5\n') == {ENGINE: 4}
    assert upstream(engine=b'def f():\n    return 7\n') == {ENGINE: 1}
    assert upstream(own=b'y = 1\n') == {OWN: 0}
    assert upstream() == {}



RULE = 'piarun/providers/aws/rules/findings/a.json'


@pytest.mark.parametrize('line, common', [
    ('{', True), ('],', True), ('"args": ["ingress", "22"],', True), ('["this", "withoutKey", "Encrypted"],', True),
    ('"enabled": true, "level": "danger"', True), ('"dashboard_name": "Load Balancers",', True), ('"Oracle DB",', True),
    ('"https://docs.aws.amazon.com/a/b.html",', True),
    ('"description": "Buckets",', True), ('"description": "Open Buckets",', False), ('"Open buckets",', False),
    ('"name": "CIS Amazon Web Services Foundations",', False), ('"https://example.org/a.html",', False), ('"about": "All rules",', False),
    ('"See https://docs.aws.amazon.com/a.html",', False), ('"https://docs.aws.amazon.com.example.org/a.html",', False)])
def test_only_the_format_of_a_rule_file_does_not_count(monkeypatch, line, common):
    raw = f'{"a" * 40} 1 1 1\nboundary\n\t    {line}\n'.encode()
    monkeypatch.setattr(pci_git, 'git', lambda *_, **__: raw)
    assert pci_git.blame('old', 'new', RULE, {}, inherited.common_lines(RULE)) == (0 if common else 1, 1)
    for path in (RULE.replace('piarun', 'ScoutSuite'), 'piarun/rules/data/a.json'):
        assert inherited.common_lines(path) is not inherited.RULE_FORMAT


SIGNATURE = "    async def fetch_all(self, regions=None, excluded_regions=None, partition_name='aws', **kwargs):"


@pytest.mark.parametrize('line, common', [
    ('import json', True), ('import os.path as p', True), ('    from botocore.exceptions import ClientError', True),
    ('from a import b, c as d', True), (SIGNATURE, True), (SIGNATURE.replace('kwargs', 'more'), False),
    ('import json; load()', False), ('from a import (', False), ('import json  # why', False), ('return 1', False),
    ('    async def fetch_all(self):', False)])
def test_lines_that_any_program_has_count_only_outside_of_the_new_package(monkeypatch, line, common):
    raw = f'{"a" * 40} 1 1 1\nboundary\n\t{line}\n{"b" * 40} 2 2 1\n\tnew = 1\n'.encode()
    monkeypatch.setattr(pci_git, 'git', lambda *_, **__: raw)
    assert pci_git.blame('old', 'new', 'piarun/a.py', {}, inherited.common_lines('piarun/a.py')) == (0 if common else 1, 2)
    assert pci_git.blame('old', 'new', IAM, {}, inherited.common_lines(IAM)) == (1, 2)


def test_a_whole_copy_in_the_new_package_counts_with_its_imports(upstream, monkeypatch):
    copy = b'import json\n' + OLD
    monkeypatch.setattr(pci_git, 'tree', lambda commit, **_: {ENGINE: copy} if commit == UPSTREAM else {'piarun/a.py': copy})
    assert inherited.Upstream({}).count('now', ['piarun/a.py']) == {'piarun/a.py': 5}


def test_two_empty_files_are_not_the_same_file(upstream):
    assert upstream(own=b'\n') == {OWN: 0}


@pytest.mark.parametrize('path, counted', [
    (ENGINE, True), ('scout.py', True), ('piarun/model/place.py', True), ('tests/test_rule.py', False), ('LICENSE', False),
    ('ScoutSuite/output/data/includes.zip', False), ('ScoutSuite/data/aws/ip-ranges/aws.json', False),
    ('ScoutSuite/output/data/inc-scoutsuite/licenses/GPL-2.0.txt', False), ('ScoutSuite/example.key', False)])
def test_only_production_files_that_somebody_wrote_are_counted(path, counted):
    assert inherited.is_counted(path) is counted


def test_a_file_belongs_to_the_phase_that_replaces_it():
    lines = {ENGINE: 4, IAM: 5, 'ScoutSuite/providers/gcp/provider.py': 6, 'piarun/engine/run.py': 1}
    assert inherited.by_phase(lines) == {'PCI-04': 4, 'PCI-05': 5, 'PCI-09B': 6, 'piarun': 1}


def test_hidden_files_and_undeclared_folders_are_found():
    assert inherited.not_counted([ENGINE, 'ScoutSuite/a.key', 'piarun/b.png', 'tests/c.png', 'ScoutSuite/output/data/includes.zip']) \
        == {'ScoutSuite/a.key', 'piarun/b.png'}
    assert inherited.unsorted([ENGINE, 'tests/a.py', 'setup.py', 'elsewhere/a.py']) == {'elsewhere'}


def record(rules):
    return {'rules': rules, 'lines': {}, 'audited': {}, 'adjustments': [], 'rollbacks': [], 'not_counted': {}}


def test_a_missing_commit_is_an_error(monkeypatch):
    def missing(*arguments):
        raise pci_inherited_lines.subprocess.CalledProcessError(128, arguments)
    monkeypatch.setattr(pci_git, 'git', missing)
    for commit, message in (('', 'no commit to compare with'), ('abc', 'commit abc is not in this repository')):
        with pytest.raises(RuntimeError, match=message):
            pci_inherited_lines.main(['check', '--base', commit])


@pytest.fixture
def two_commits(monkeypatch, upstream):
    """A base with the engine file and an own file, and a folder without the first and with a copy of it."""
    upstream()
    trees = {UPSTREAM: {ENGINE: OLD, IAM: OLD + b'x = 3\n'}, 'base': {ENGINE: OLD, OWN: b'y = 1\n'},
             'folder': {OWN: b'y = 1\n', 'ScoutSuite/core/copy.py': OLD, IAM: b'x = 3\n'}}
    monkeypatch.setattr(pci_git, 'tree', lambda commit, **_: trees[commit])
    monkeypatch.setattr(pci_git, 'blame', lambda old, new, path, environment, common: (
        sum(line in trees[old].get(path, b'').splitlines() for line in trees[new][path].splitlines()), 0))
    monkeypatch.setattr(pci_inherited_lines, 'snapshot', lambda environment: 'folder')
    return pci_inherited_lines.Count('base', {})


def test_the_short_way_equals_a_full_count(two_commits):
    assert sorted(two_commits.changed) == ['ScoutSuite/core/copy.py', ENGINE, IAM]
    assert two_commits.since({'PCI-04': 4}) == {'PCI-04': 4, 'PCI-05': 1}
    assert two_commits.numbers(None, short=False) == ({'PCI-04': 4, 'PCI-05': 1}, {'PCI-04': 4, 'PCI-05': 0})
    assert pci_inherited_lines.compare(two_commits) == []


def test_a_difference_between_both_ways_is_reported(two_commits, monkeypatch):
    monkeypatch.setattr(two_commits, 'since', lambda recorded: {'PCI-04': 5})
    assert pci_inherited_lines.compare(two_commits) == [
        'PCI-04: 5 by the short way, 4 by the full count', 'PCI-05: 0 by the short way, 1 by the full count']


@pytest.mark.parametrize('command, rules, short', [('check', 'now', True), ('check', 'earlier', False), ('full', 'now', False)])
def test_the_short_way_is_used_only_with_unchanged_rules(monkeypatch, command, rules, short):
    class Count:
        base, changed, new = 'base', [], []

        def numbers(self, before, asked):
            assert asked is short
            return {}, {}
    monkeypatch.setattr(pci_inherited_lines, 'record_of', lambda commit: record(rules))
    monkeypatch.setattr(inherited, 'rules_digest', lambda root: 'now')
    pci_inherited_lines.judge(Count(), command)


def test_every_module_that_decides_what_is_counted_belongs_to_the_rules():
    root = Path(__file__).resolve().parents[1]
    for path in inherited.RULES:
        used = re.findall(r'^from tools(?:\.(\w+))? import ([\w, ]+)', (root / path).read_text(encoding='utf-8'), re.M)
        names = {f'tools/{module}.py' if module else f'tools/{name.strip()}.py' for module, found in used
                 for name in found.split(',') if module != 'ratchet'}
        assert names <= set(inherited.RULES)


def test_the_licence_text_is_still_in_the_repository_and_in_the_reports():
    root = Path(__file__).resolve().parents[1]
    texts = [(root / path).read_text(encoding='utf-8') for path in (
        'LICENSE', 'ScoutSuite/output/data/inc-scoutsuite/licenses/GPL-2.0.txt')]
    assert texts[0] == texts[1] and 'GNU GENERAL PUBLIC LICENSE' in texts[0]


@pytest.mark.parametrize('system, reads_history', [('Linux', True), ('Windows', False)])
def test_the_ci_runs_each_gate_once(monkeypatch, tmp_path, system, reads_history):
    commands = []
    pipeline = ci.Pipeline(tmp_path, 'lint')
    monkeypatch.setattr(pipeline, 'run', lambda command, **_: None)
    monkeypatch.setattr(pipeline, '_run_tool', lambda *arguments: commands.append(arguments))
    monkeypatch.setattr(ci.platform, 'system', lambda: system)
    monkeypatch.setenv('RATCHET_BASE', 'abc')
    pipeline.lint()
    ratchets = ['tools/architecture_ratchet.py', *['tools/pci_inherited_lines.py'] * reads_history]
    of_rules = [('tools/pci_rule_texts.py',), ('tools/compare_rules.py',)] * reads_history
    assert commands == [(script, 'check', '--base', 'abc') for script in ratchets] + of_rules


def test_the_ci_fetches_the_revisions_that_the_gates_read():
    workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/offline.yml').read_text(encoding='utf-8')
    assert re.findall(r'UPSTREAM: ([0-9a-f]{40})', workflow) == [UPSTREAM]
    assert re.findall(r'RULES: ([0-9a-f]{40})', workflow) == [compare_rules.REFERENCE]
