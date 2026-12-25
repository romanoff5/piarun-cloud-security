"""The number of inherited lines only goes down. It shows progress and does not prove independence.

check    compare the recorded numbers with the code. Only files that changed since --base are counted; default: HEAD
full     count every file, for the end of a phase and after a change of the rules in tools/pci_provenance.py
update   write lower numbers. It refuses higher ones

docs/architecture-ratchet.md explains it. The audited upstream revision must be in the repository.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import pci_git  # noqa: E402
from tools.pci_provenance import UPSTREAM  # noqa: E402
from tools.ratchet import inherited  # noqa: E402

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
    """A temporary commit of the production files as they are in the folder."""
    pci_git.git('read-tree', 'HEAD', env=environment)
    pci_git.git('add', '--all', '--', *inherited.PRODUCTION, env=environment)
    return pci_git.commit_index(environment)


def recorded_at(commit):
    """The numbers of a commit, or None if it has none yet."""
    if RECORD not in pci_git.tree(commit):
        return None
    return json.loads(pci_git.git('show', f'{commit}:{RECORD}'))


def count(base, everything):
    """({phase: lines} of the folder, the numbers recorded in the base commit)"""
    require(base)
    require(UPSTREAM)
    before = recorded_at(base)
    with tempfile.TemporaryDirectory(prefix='pci-lines-') as folder:
        environment = pci_git.private_store(folder)
        now = snapshot(environment)
        upstream = inherited.Upstream(environment)
        old, new = pci_git.tree(base), pci_git.tree(now, env=environment)
        if everything or before is None:
            return dict(inherited.by_phase(upstream.count(now, filter(inherited.is_counted, new)))), before
        changed = [path for path in {**old, **new} if old.get(path) != new.get(path) and inherited.is_counted(path)]
        print(f'{len(changed)} production files changed since {base[:9]}')
        return inherited.expected(before, upstream.count(base, changed), upstream.count(now, changed)), before


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', nargs='?', choices=('check', 'full', 'update'), default='check')
    parser.add_argument('--base', default='HEAD', help='earlier commit whose numbers must not be exceeded')
    options = parser.parse_args(arguments)
    counted, before = count(options.base, options.command == 'full')
    path = ROOT / RECORD
    if options.command == 'update':
        found = inherited.problems(counted, counted, before)
        if not found:
            path.write_text(json.dumps(counted, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    else:
        found = inherited.problems(json.loads(path.read_text(encoding='utf-8')), counted, before)
    print(*found, f'Inherited lines: {sum(counted.values())}, {len(found)} problems', sep='\n')
    return 1 if found else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f'Inherited lines: {error}')
