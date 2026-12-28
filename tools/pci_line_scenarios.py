"""Show that the short count of inherited lines equals a full count, for each kind of change that Git knows.

Builds a chain of commits in a clone in a temporary folder and counts every file of every commit. The short way must give the
same numbers for each step, and each file that did not change must keep its number. Takes some minutes. The repository itself
is only read.
"""
import csv
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import pci_git, pci_inherited_lines  # noqa: E402
from tools.negative.line_cases import upstream  # noqa: E402
from tools.pci_negative_checks import DisposableClone  # noqa: E402
from tools.pci_provenance import UPSTREAM  # noqa: E402
from tools.ratchet import inherited  # noqa: E402

# Files of a provider that no ticket replaces soon, so that they are still there.
CORE, AWS, OTHER = 'ScoutSuite/core/', 'ScoutSuite/providers/aws/facade/', 'ScoutSuite/providers/aliyun/facade/'


def _half(text):
    lines = text.splitlines(keepends=True)
    return ''.join(lines[:len(lines) // 2])


def _windows(text):
    return text.replace('\r\n', '\n').replace('\n', '\r\n')


def _unix(text):
    return text.replace('\r\n', '\n')


def additions(clone):
    clone.edit({CORE + 'own.py': 'NAME = "nobody wrote this before"\n', CORE + 'old_copy.py': upstream(CORE + 'conditions.py'),
                CORE + 'part_copy.py': 'OWN = 1\n' + _half(upstream(CORE + 'ruleset.py'))})


def modifications(clone):
    """Also moves lines between two files: Git finds them only if it looks into files that did not change."""
    text = (clone.root / OTHER / 'ram.py').read_bytes().decode('utf-8')
    rest = text[len(_half(text)):]
    clone.edit({OTHER + 'ram.py': _half, OTHER + 'ecs.py': lambda other: other + rest, CORE + 'console.py': lambda other: other + 'X = 1\n'})


def deletions(clone):
    clone.edit({OTHER + 'ram.py': None, CORE + 'part_copy.py': None, 'ScoutSuite/output/html.py': None})


def renames(clone):
    clone.git('mv', CORE + 'fs.py', CORE + 'files.py')
    clone.git('mv', CORE + 'exceptions.py', CORE + 'errors.py')
    clone.edit({CORE + 'errors.py': lambda text: text + 'X = 1\n'})


def moves(clone):
    clone.git('mv', AWS + 'utils.py', 'ScoutSuite/providers/gcp/facade/aws_utils.py')
    clone.git('mv', CORE + 'files.py', 'piarun/engine/files.py')


def copies(clone):
    text = (clone.root / CORE / 'server.py').read_bytes().decode('utf-8')
    clone.edit({CORE + 'server_copy.py': text, 'ScoutSuite/providers/azure/server_copy.py': 'X = 1\n' + text})


def extensions(clone):
    clone.git('mv', CORE + 'old_copy.py', CORE + 'old_copy.txt')
    clone.git('mv', CORE + 'server_copy.py', CORE + 'server_copy.js')
    clone.git('mv', 'ScoutSuite/output/result_encoder.py', 'ScoutSuite/output/result_encoder.png')


def windows_line_endings(clone):
    clone.edit({CORE + name: _windows for name in ('server.py', 'own.py', 'console.py')})


def unix_line_endings(clone):
    clone.edit({CORE + 'server.py': _unix, CORE + 'console.py': lambda text: _unix(text).replace('    ', '  ')})


def merge(clone):
    """Both sides change files; one file comes from the other side only."""
    start = clone.git('rev-parse', 'HEAD')
    clone.git('checkout', '--quiet', '-b', 'side')
    clone.edit({OTHER + 'ecs.py': _half, 'ScoutSuite/output/from_side.py': upstream('ScoutSuite/output/html.py')})
    clone.git('add', '--all')
    clone.git('commit', '--quiet', '-m', 'side')
    clone.git('checkout', '--quiet', '-B', 'chain', start)
    clone.edit({CORE + 'own.py': None})
    clone.git('add', '--all')
    clone.git('commit', '--quiet', '-m', 'other side')
    clone.git('merge', '--quiet', '--no-commit', '--no-ff', 'side')


def _touch(clone, number):
    paths = [path for path in clone.git('ls-files', '--', 'ScoutSuite/*.py').splitlines()
             if (clone.root / path).stat().st_size > 500][:number]
    assert len(paths) == number
    clone.edit(dict.fromkeys(paths, lambda text: text + '\nCHANGED = True\n'))


def change_of_50_files(clone):
    _touch(clone, 50)


def change_of_125_files(clone):
    """The largest commit of this repository since the fork changed 122 production files."""
    _touch(clone, 125)


def change_of_250_files(clone):
    _touch(clone, 250)


def deletion_of_a_provider(clone):
    """The kind of large change that the next phases make."""
    clone.git('rm', '-r', '--quiet', 'ScoutSuite/providers/gcp')


STEPS = (additions, modifications, deletions, renames, moves, copies, extensions, windows_line_endings, unix_line_endings, merge,
         change_of_50_files, change_of_125_files, change_of_250_files, deletion_of_a_provider)


def full(commit):
    """{path: lines} with nothing shared with another count."""
    with tempfile.TemporaryDirectory(prefix='pci-full-') as folder:
        counter = inherited.Upstream(pci_git.private_store(folder))
        return counter.count(commit, filter(inherited.is_counted, pci_git.tree(commit)))


def short(base, commit, recorded):
    """(changed files, {phase: lines}, seconds) by the way of the CI."""
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='pci-short-') as folder:
        count = pci_inherited_lines.Count(base, pci_git.private_store(folder))
        assert pci_git.tree(count.now, env=count.upstream.environment) == pci_git.tree(commit), 'the folder is not the commit'
        return len(count.changed), +inherited.collections.Counter(count.since(recorded)), time.monotonic() - started


def compare(name, base, commit, before, after):
    """One row of the table."""
    old, new = pci_git.tree(base), pci_git.tree(commit)
    moved = [path for path in {**before, **after} if old.get(path) == new.get(path) and before.get(path) != after.get(path)]
    expected = +inherited.by_phase(after)
    changed, found, seconds = short(base, commit, inherited.by_phase(before))
    good = found == expected and not moved
    return name, changed, sum(before.values()), sum(found.values()), sum(after.values()), f'{seconds:.1f}', \
        'yes' if good else f'NO: {expected - found} {found - expected} {moved[:5]}'


def chain(clone):
    """Rows for all steps, and for the merge against its second parent."""
    started = time.monotonic()
    base, before = clone.git('rev-parse', 'HEAD'), full('HEAD')
    print(f'full count of one commit: {time.monotonic() - started:.1f} s', flush=True)
    first = base
    counts = {base: before}
    for step in STEPS:
        step(clone)
        clone.git('add', '--all')
        clone.git('commit', '--quiet', '--allow-empty', '-m', step.__name__)
        base, commit = clone.git('rev-parse', 'HEAD^'), clone.git('rev-parse', 'HEAD')
        counts.setdefault(base, None)
        counts[base] = counts[base] or full(base)
        counts[commit] = full(commit)
        yield compare(step.__name__.replace('_', ' '), base, commit, counts[base], counts[commit])
        if step is merge:
            side = clone.git('rev-parse', 'HEAD^2')
            yield compare('merge, against its second parent', side, commit, full(side), counts[commit])
    yield compare('all steps at once', first, commit, before, counts[commit])


def main():
    rows, header = [], ('change', 'changed files', 'before', 'short way', 'full count', 'seconds of the short way', 'equal')
    with tempfile.TemporaryDirectory(prefix='pci-lines-', ignore_cleanup_errors=True) as folder:
        clone = DisposableClone(ROOT, folder)
        clone.git('checkout', '--quiet', '-B', 'chain')
        clone.git('config', 'user.name', 'test')
        pci_git.ROOT = pci_inherited_lines.ROOT = clone.root
        pci_git.git('cat-file', '-e', UPSTREAM)
        print('commit', clone.git('rev-parse', 'HEAD'), flush=True)
        for row in chain(clone):
            rows.append(row)
            print(*row, sep=' | ', flush=True)
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'w', encoding='utf-8', newline='') as file:
            csv.writer(file, lineterminator='\n').writerows([header, *rows])
    return int(any(row[-1] != 'yes' for row in rows))


if __name__ == '__main__':
    sys.exit(main())
