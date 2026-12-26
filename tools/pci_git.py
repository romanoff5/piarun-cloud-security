"""Read Git objects for the PCI audit tools: trees, files and the lines that come from an earlier commit.

Starts no process except git and needs no network. Never writes to the repository.
"""
import os
from pathlib import Path
import re
import subprocess

from tools.pci_exclusions import unread

ROOT = Path(__file__).resolve().parents[1]
# Settings of a user, replaced objects and converters must not change a count.
NEUTRAL = ('--no-replace-objects', '-c', 'diff.algorithm=myers', '-c', 'blame.ignoreRevsFile=')
BLAME_HEADER = re.compile(rb'^(\^?)([0-9a-f]{40}) \d+ \d+')


def git(*arguments, **options):
    return subprocess.run(['git', '-C', str(ROOT), *NEUTRAL, *arguments], check=True, capture_output=True, **options).stdout


def private_store(folder):
    """The environment in which new objects and the index go to a temporary folder."""
    store = Path(git('rev-parse', '--path-format=absolute', '--git-path', 'objects').decode().strip())
    objects = Path(folder) / 'objects'
    objects.mkdir()
    environment = {**os.environ, 'GIT_OBJECT_DIRECTORY': str(objects), 'GIT_ALTERNATE_OBJECT_DIRECTORIES': str(store),
                   'GIT_INDEX_FILE': str(Path(folder) / 'index')}
    for role in ('AUTHOR', 'COMMITTER'):
        environment.update({f'GIT_{role}_NAME': 'audit', f'GIT_{role}_EMAIL': 'audit@invalid', f'GIT_{role}_DATE': '@0 +0000'})
    return environment


def commit_index(environment, *parent):
    content = git('write-tree', env=environment).decode().strip()
    return git('commit-tree', *parent, '-m', 'audit', content, env=environment).decode().strip()


def comparable_history(upstream, audited, environment, skip=lambda path: False):
    """Two commits, upstream then audited, without the excluded paths, and the environment to read them.

    Copy detection of git blame reads any file of a commit. Files that are not in the commit cannot be read. The
    trees hold blob IDs only. skip: names further files in which no copied lines are looked for.
    """
    parent, commits = [], []
    for commit in (upstream, audited):
        git('read-tree', commit, env=environment)
        excluded = [path for path in tree(commit, env=environment) if unread(path) or skip(path)]
        if excluded:
            git('update-index', '--force-remove', '--', *excluded, env=environment)
        commits.append(commit_index(environment, *parent))
        parent = ['-p', commits[-1]]
    return commits, environment


def tree(commit, **options):
    """Path to blob ID. A symlink's content is its target, as on a checkout without symlink support."""
    rows = git('ls-tree', '-r', '-z', commit, **options).decode('utf-8').split('\0')
    return {row.split('\t', 1)[1]: row.split()[2] for row in rows if row}


def read_blobs(blobs, **options):
    """Read many blobs through one git process."""
    names = sorted(set(blobs))
    raw = git('cat-file', '--batch', input='\n'.join(names).encode() + b'\n', **options)
    result, position = {}, 0
    for name in names:
        end = raw.index(b'\n', position)
        size = int(raw[position:end].split()[2])
        result[name] = raw[end + 1:end + 1 + size]
        position = end + 1 + size + 1
    return result


def blame(upstream, audited, path, environment, common=None):
    """(lines of the audited file that are already in the upstream tree, all lines), blank lines left out.

    ``-M`` follows moved lines. ``-C`` three times looks for copied lines in every upstream file; with less, Git looks
    only in files that also changed, or only for new files. ``--no-follow`` ignores which files were deleted. So the
    result depends on this file and on the upstream tree, and on no other file of the audited tree.
    common: a pattern for whole lines that are not counted as old, because any program has them.
    """
    raw = git('blame', '--no-follow', '--no-textconv', '--porcelain', '-w', '-M', '-C', '-C', '-C',
              upstream + '..' + audited, '--', path, env=environment)
    boundary, commit, old, total = set(), None, 0, 0
    for line in raw.split(b'\n'):
        header = BLAME_HEADER.match(line)
        if header:
            commit = header.group(2)
        elif line == b'boundary':
            boundary.add(commit)
        elif line.startswith(b'\t') and line.strip():
            total += 1
            old += commit in boundary and not (common and common.fullmatch(line.strip()))
    return old, total
