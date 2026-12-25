"""The number of inherited lines only goes down. Tests may not start Git, so the reading of its objects is replaced."""
from pathlib import Path
import re

import pytest

from tools import pci_git, pci_inherited_lines
from tools.pci_provenance import UPSTREAM
from tools.ratchet import inherited

ENGINE, IAM, OWN = 'ScoutSuite/core/rule.py', 'ScoutSuite/providers/aws/facade/iam.py', 'ScoutSuite/core/address_ranges.py'
OLD = b'def f():\n    return 1\n\n\ndef g():\n    return 2\n'


@pytest.fixture
def upstream(monkeypatch):
    """An upstream revision with two files. Blame finds the lines that also exist in the file of the same name."""
    trees = {UPSTREAM: {ENGINE: OLD, IAM: OLD + b'x = 3\n'}}
    monkeypatch.setattr(pci_git, 'tree', lambda commit, **_: trees[commit])
    monkeypatch.setattr(pci_git, 'read_blobs', lambda blobs, **_: {blob: blob for blob in blobs})
    monkeypatch.setattr(pci_git, 'comparable_history', lambda old, new, environment: ((old, new), environment))

    def blame(old, new, path, environment):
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


def test_two_empty_files_are_not_the_same_file(upstream):
    assert upstream(own=b'\n') == {OWN: 0}


@pytest.mark.parametrize('path, counted', [
    (ENGINE, True), ('scout.py', True), ('piarun/model/place.py', False), ('tests/test_rule.py', False), ('LICENSE', False),
    ('ScoutSuite/output/data/includes.zip', False), ('ScoutSuite/data/aws/ip-ranges/aws.json', False),
    ('ScoutSuite/output/data/inc-scoutsuite/licenses/GPL-2.0.txt', False), ('ScoutSuite/example.key', False)])
def test_only_production_files_that_somebody_wrote_are_counted(path, counted):
    assert inherited.is_counted(path) is counted


def test_a_file_belongs_to_the_phase_that_replaces_it():
    assert inherited.by_phase({ENGINE: 4, IAM: 5, 'ScoutSuite/providers/gcp/provider.py': 6}) == {
        'PCI-04': 4, 'PCI-05': 5, 'PCI-09B': 6}


def test_the_expected_number_follows_from_the_files_that_changed():
    recorded = {'PCI-04': 10, 'PCI-05': 5, 'PCI-06': 1}
    assert inherited.expected(recorded, {ENGINE: 4, IAM: 5}, {ENGINE: 3}) == {'PCI-04': 9, 'PCI-06': 1}
    assert inherited.expected(recorded, {}, {IAM: 2}) == {'PCI-04': 10, 'PCI-05': 7, 'PCI-06': 1}


@pytest.mark.parametrize('recorded, counted, before, messages', [
    (5, 5, 5, []), (4, 4, 5, []), (5, 5, None, []),
    (5, 6, 5, ['PCI-04: 6 inherited lines, allowed 5']),
    (5, 4, 5, ['PCI-04: 4 inherited lines, recorded 5. Run "update"']),
    (6, 6, 5, ['PCI-04: the recorded number was raised from 5 to 6']),
    (0, 3, 0, ['PCI-04: 3 inherited lines, allowed 0'])])
def test_higher_fails_and_lower_must_be_recorded(recorded, counted, before, messages):
    numbers = [None if value is None else {'PCI-04': value} if value else {} for value in (recorded, counted, before)]
    assert inherited.problems(*numbers) == messages


def test_less_in_one_phase_does_not_allow_more_in_another():
    found = inherited.problems({'PCI-04': 1, 'PCI-05': 9}, {'PCI-04': 1, 'PCI-05': 9}, {'PCI-04': 5, 'PCI-05': 5})
    assert found == ['PCI-05: the recorded number was raised from 5 to 9']


def test_a_missing_commit_is_an_error(monkeypatch):
    def missing(*arguments):
        raise pci_inherited_lines.subprocess.CalledProcessError(128, arguments)
    monkeypatch.setattr(pci_git, 'git', missing)
    for commit, message in (('', 'no commit to compare with'), ('abc', 'commit abc is not in this repository')):
        with pytest.raises(RuntimeError, match=message):
            pci_inherited_lines.count(commit, everything=False)


def test_update_writes_lower_numbers_only(monkeypatch, tmp_path, capsys):
    (tmp_path / 'tools/ratchet').mkdir(parents=True)
    record = tmp_path / pci_inherited_lines.RECORD
    record.write_text('{"PCI-04": 5}', encoding='utf-8')
    monkeypatch.setattr(pci_inherited_lines, 'ROOT', tmp_path)
    for counted, code, text in (({'PCI-04': 6}, 1, '{"PCI-04": 5}'), ({'PCI-04': 4}, 0, '{\n "PCI-04": 4\n}\n')):
        monkeypatch.setattr(pci_inherited_lines, 'count', lambda *_, result=counted: (result, {'PCI-04': 5}))
        assert pci_inherited_lines.main(['update']) == code
        assert record.read_text(encoding='utf-8') == text
    assert 'raised from 5 to 6' in capsys.readouterr().out


def test_the_ci_fetches_the_audited_revision():
    workflow = (Path(__file__).resolve().parents[1] / '.github/workflows/offline.yml').read_text(encoding='utf-8')
    assert re.findall(r'UPSTREAM: ([0-9a-f]{40})', workflow) == [UPSTREAM]
