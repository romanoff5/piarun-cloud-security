"""The architecture ratchet fails for new and worse code, for a loosened baseline and for exceptions that are not in order."""
import datetime
import json

import pytest

from tools.architecture_ratchet import BASELINE, EXCEPTIONS, Ratchet
from tools.ratchet import allowances
from tools.ratchet.repository import Repository


TODAY = datetime.date(2027, 1, 1)
TICKET = '.scratch/x/issues/01-x.md'
EXCEPTION = {'path': 'a.py', 'symbol': 'f', 'metric': 'function_lines', 'value': 70, 'reason': 'r', 'alternatives': 'none',
             'approval': 'owner, 2026-12-25', 'ticket': TICKET, 'expires': '2027-01-01'}


def long(lines, name='f', word='a'):
    return f'def {name}():\n' + f'    {word} = 1\n' * (lines - 1)


class FakeRepository(Repository):
    """A folder as the working tree, and dictionaries as commits. Tests may not start Git."""

    def __init__(self, root, files, commits=(), renamed=()):
        super().__init__(root, run=None)
        self.commits, self.renamed = dict(commits), dict(renamed)
        for path, text in {EXCEPTIONS: '[]', TICKET: '', **files}.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding='utf-8')

    def source_paths(self):
        return sorted(path.relative_to(self.root).as_posix() for path in self.root.rglob('*')
                      if path.suffix in ('.py', '.js'))

    def require_commit(self, commit):
        if commit not in self.commits:
            raise RuntimeError('unknown commit')

    def read_at(self, commit, path):
        return self.commits[commit].get(path)

    def renamed_since(self, commit):
        return self.renamed


def baseline(**values):
    """long__f=60 allows 60 lines for f in long.py."""
    return allowances.to_json({(name.split('__')[0] + '.py', name.split('__')[1], 'function_lines'): value
                               for name, value in values.items()})


def ratchet(root, files, **more):
    return Ratchet(FakeRepository(root, files, **more), TODAY)


@pytest.mark.parametrize('lines, problems', [
    (60, []), (61, ['a.py f function_lines: 61, allowed 60']),
    (55, ['a.py f function_lines: better than the baseline (55, was 60). Run "update"']),
    (10, ['a.py f function_lines: better than the baseline (within the limit, was 60). Run "update"'])])
def test_existing_violation(tmp_path, lines, problems):
    subject = ratchet(tmp_path, {'a.py': long(lines), BASELINE: baseline(a__f=60)})
    assert subject.problems() == problems
    assert (tmp_path / BASELINE).read_text(encoding='utf-8') == baseline(a__f=60)  # A check never writes.


def test_new_code_in_a_bad_file_does_not_hide_behind_it(tmp_path):
    subject = ratchet(tmp_path, {'a.py': long(60) + long(51, 'g'), BASELINE: baseline(a__f=60)}, commits={'HEAD': {}})
    assert subject.problems() == ['a.py g function_lines: 51, allowed 50']
    with pytest.raises(ValueError, match='a.py g function_lines: 51'):
        subject.update()


def test_update_lowers_and_forgets_but_never_raises(tmp_path):
    files = {'a.py': long(55), BASELINE: baseline(a__f=60, gone__f=80)}
    ratchet(tmp_path, files, commits={'HEAD': {}}).update()
    assert (tmp_path / BASELINE).read_text(encoding='utf-8') == baseline(a__f=55)


@pytest.mark.parametrize('moved, allowed', [
    (long(60, 'renamed'), True), (long(60, word='b'), False), (long(60) + '\n\n' + long(60, 'copy'), False)])
def test_code_that_moved_unchanged_keeps_its_allowance_once(tmp_path, moved, allowed):
    before = {'a.py': long(60), BASELINE: baseline(a__f=60)}
    subject = ratchet(tmp_path, {'b.py': moved, BASELINE: baseline(a__f=60)}, commits={'HEAD': before, 'main': before})
    if not allowed:
        with pytest.raises(ValueError, match='b.py'):
            subject.update()
        return
    subject.update()
    assert subject.problems() == [] and subject.loosened_since('main') == []


def test_only_files_that_lost_code_are_read_from_the_earlier_commit(tmp_path):
    before = {'a.py': long(60), 'b.py': long(60), BASELINE: baseline(a__f=60, b__f=60)}
    subject = ratchet(tmp_path, {**before, 'b.py': long(60, 'moved'), BASELINE: baseline(a__f=60, b__moved=60)},
                      commits={'main': before})
    asked, read_at = [], subject.repository.read_at
    subject.repository.read_at = lambda commit, path: asked.append(path) or read_at(commit, path)
    assert subject.loosened_since('main') == []
    assert asked == [BASELINE, 'b.py']


def test_a_renamed_file_keeps_its_allowances_but_not_more(tmp_path):
    commits = {'main': {'a.py': long(60), BASELINE: baseline(a__f=60)}}
    for lines, expected in ((60, []), (61, ['b.py f function_lines: the baseline was raised from 60 to 61'])):
        files = {'b.py': long(lines, word='changed'), BASELINE: baseline(b__f=lines)}
        subject = ratchet(tmp_path, files, commits=commits, renamed={'a.py': 'b.py'})
        assert subject.loosened_since('main') == expected


@pytest.mark.parametrize('present, problem', [
    (baseline(a__f=61), 'a.py f function_lines: the baseline was raised from 60 to 61'),
    (baseline(a__f=60, a__g=51), 'a.py g function_lines: the baseline was raised from 50 to 51')])
def test_a_loosened_baseline_fails_although_the_code_agrees_with_it(tmp_path, present, problem):
    code = long(61) if '61' in present else long(60) + long(51, 'g')
    before = {'a.py': long(60), BASELINE: baseline(a__f=60)}
    subject = ratchet(tmp_path, {'a.py': code, BASELINE: present}, commits={'main': before})
    assert subject.problems() == []
    assert subject.loosened_since('main') == [problem]


def test_a_missing_commit_is_an_error_and_the_first_baseline_is_none(tmp_path):
    subject = ratchet(tmp_path, {'a.py': long(60), BASELINE: baseline(a__f=60)}, commits={'main': {}})
    assert subject.loosened_since('main') == []
    with pytest.raises(RuntimeError, match='unknown commit'):
        subject.loosened_since('shallow')
    with pytest.raises(RuntimeError, match='RATCHET_BASE'):
        Repository(tmp_path, run=None).require_commit('')


@pytest.mark.parametrize('change, problem', [
    ({}, None), ({'value': 60}, 'a.py f function_lines: 70, allowed 50'), ({'expires': '2026-12-31'}, 'expired on 2026-12-31'),
    ({'approval': ''}, "fields: ['approval']"), ({'reason': None}, "fields: ['reason']"), ({'note': 'x'}, "fields: ['note']"),
    ({'ticket': '.scratch/none.md'}, 'there is no ticket'), ({'symbol': 'g'}, 'the exception is not needed any more')])
def test_exceptions(tmp_path, change, problem):
    exceptions = json.dumps([{**EXCEPTION, **change}])
    found = ratchet(tmp_path, {'a.py': long(70), BASELINE: baseline(), EXCEPTIONS: exceptions}).problems()
    assert found == [] if problem is None else any(problem in text for text in found), found


def test_a_baseline_for_other_limits_is_refused():
    with pytest.raises(ValueError, match='other limits'):
        allowances.from_json(baseline().replace('200', '300'))


@pytest.mark.parametrize('code, output, error', [(0, 'x', None), (128, '', 'git cat-file failed: no such commit')])
def test_git_errors_are_not_swallowed(tmp_path, code, output, error):
    class Result:
        returncode, stdout, stderr = code, output, 'no such commit\n'

    repository = Repository(tmp_path, run=lambda *_, **__: Result)
    if error is None:
        return repository.require_commit('abc')
    with pytest.raises(RuntimeError, match=error):
        repository.require_commit('abc')


def test_renames_and_sources_are_read_from_git(tmp_path):
    answers = {'diff': 'R090\0old.py\0new.py\0R100\0a b.py\0c.py\0', 'ls-files': 'a.py\0gone.py\0a.txt\0'}

    def run(command, **_):
        return type('Result', (), {'returncode': 0, 'stdout': answers[command[3]], 'stderr': ''})

    (tmp_path / 'a.py').write_text('', encoding='utf-8')
    repository = Repository(tmp_path, run=run)
    assert repository.renamed_since('main') == {'old.py': 'new.py', 'a b.py': 'c.py'}
    assert repository.source_paths() == ['a.py']
