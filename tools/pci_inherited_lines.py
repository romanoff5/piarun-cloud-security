"""The number of inherited lines only goes down. It is a migration indicator and proves no independence.

check    compare the record with the code. Only files that changed since --base are counted, unless the rules changed
full     the same, but count every file
compare  count every file of both commits, and fail if the short way gives another result
update   write lower numbers. It refuses higher ones; adjustments, rollbacks and uncounted files are added by hand

docs/architecture-ratchet.md explains it. The audited upstream revision must be in the repository.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import pci_git  # noqa: E402
from tools.pci_exclusions import unread  # noqa: E402
from tools.pci_provenance import UPSTREAM  # noqa: E402
from tools.ratchet import inherited, line_record  # noqa: E402

RECORD = 'tools/ratchet/inherited_lines.json'


def require(commit):
    """A shallow checkout may not have the commit. Counting nothing must not look like a pass."""
    if not commit:
        raise RuntimeError('no commit to compare with. The CI sets RATCHET_BASE')
    try:
        pci_git.git('cat-file', '-e', commit + '^{commit}')
    except subprocess.CalledProcessError:
        raise RuntimeError(f'commit {commit} is not in this repository') from None


def snapshot(environment):
    """A temporary commit of the files as they are in the folder. An excluded file is not read: it is listed as empty."""
    status = pci_git.git('--no-optional-locks', 'status', '--porcelain', '-z', '--untracked-files=all', '--no-renames')
    changed = [row[3:] for row in status.decode('utf-8').split('\0') if row]
    empty = pci_git.git('hash-object', '-w', '--stdin', input=b'', env=environment).decode().strip()
    names = ''.join(f'100644 {empty}\t{path}\0' if (ROOT / path).exists() else f'0 {"0" * 40}\t{path}\0'
                    for path in changed if unread(path))
    read = '\0'.join(path for path in changed if not unread(path))
    pci_git.git('read-tree', 'HEAD', env=environment)
    pci_git.git('update-index', '-z', '--index-info', env=environment, input=names.encode())
    pci_git.git('update-index', '--add', '--remove', '-z', '--stdin', env=environment, input=read.encode())
    return pci_git.commit_index(environment)


def record_of(commit):
    """The record of a commit, or None if it has none yet."""
    return json.loads(pci_git.git('show', f'{commit}:{RECORD}')) if RECORD in pci_git.tree(commit) else None


class Count:
    """The files of the folder and of an earlier commit, and their inherited lines."""

    def __init__(self, base, environment):
        self.base, self.now, self.upstream = base, snapshot(environment), inherited.Upstream(environment)
        self.old, self.new = pci_git.tree(base), pci_git.tree(self.now, env=environment)
        self.changed = [path for path in {**self.old, **self.new}
                        if self.old.get(path) != self.new.get(path) and inherited.is_counted(path)]

    def everything(self):
        """{path: lines} of the folder and of the earlier commit, every file of both counted."""
        return (self.upstream.count(self.now, filter(inherited.is_counted, self.new)),
                self.upstream.count(self.base, filter(inherited.is_counted, self.old)))

    def _other(self, known, known_commit, commit):
        """{phase: lines} of a commit from the numbers of the other commit and the files that changed."""
        removed = inherited.by_phase(self.upstream.count(known_commit, self.changed))
        added = inherited.by_phase(self.upstream.count(commit, self.changed))
        return {phase: known.get(phase, 0) - removed[phase] + added[phase] for phase in {**known, **removed, **added}}

    def since(self, recorded):
        """{phase: lines} of the folder from the numbers of the earlier commit."""
        return self._other(recorded, self.base, self.now)

    def numbers(self, before, short):
        """({phase: lines} of the folder, the same of the earlier commit), by the short way if it is allowed."""
        if short:
            return self.since(before['lines']), before['lines']
        full = dict(inherited.by_phase(self.upstream.count(self.now, filter(inherited.is_counted, self.new))))
        return full, self._other(full, self.now, self.base)


def compare(count):
    """Differences between the short way and a full count."""
    new, old = count.everything()
    found = [f'{path}: {old.get(path)} and {new.get(path)} lines, but the file did not change'
             for path in {**old, **new} if path not in count.changed and old.get(path) != new.get(path)]
    short, full = count.since(inherited.by_phase(old)), inherited.by_phase(new)
    return found + [f'{phase}: {short.get(phase, 0)} by the short way, {full[phase]} by the full count'
                    for phase in {**short, **full} if short.get(phase, 0) != full[phase]]


def judge(count, command):
    """(record, problems) after counting what the command and the state of the record ask for."""
    before, rules = record_of(count.base), inherited.rules_digest(ROOT)
    record = json.loads((ROOT / RECORD).read_text(encoding='utf-8'))
    short = command != 'full' and before is not None and before['rules'] == rules
    counted, former = count.numbers(before, short)
    print(f'{len(count.changed)} production files changed since {count.base[:9]};', 'counted those' if short else 'counted all')
    if command == 'update':
        record |= {'lines': {phase: lines for phase, lines in sorted(counted.items()) if lines}, 'rules': rules}
    return record, line_record.problems(line_record.State(
        record, before, counted, former, rules, inherited.not_counted(count.new), inherited.unsorted(count.new)))


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', nargs='?', choices=('check', 'full', 'compare', 'update'), default='check')
    parser.add_argument('--base', default='HEAD', help='earlier commit whose numbers must not be exceeded')
    options, started = parser.parse_args(arguments), time.monotonic()
    require(options.base)
    require(UPSTREAM)
    with tempfile.TemporaryDirectory(prefix='pci-lines-') as folder:
        count = Count(options.base, pci_git.private_store(folder))
        if options.command == 'compare':
            found, summary = compare(count), f'{len(count.changed)} changed files, both ways'
        else:
            record, found = judge(count, options.command)
            summary = sum(record['lines'].values())
    if options.command == 'update' and not found:
        (ROOT / RECORD).write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(*found, f'Inherited lines: {summary}, {len(found)} problems, {time.monotonic() - started:.1f} s', sep='\n')
    return 1 if found else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, KeyError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f'Inherited lines: {type(error).__name__}: {error}')
