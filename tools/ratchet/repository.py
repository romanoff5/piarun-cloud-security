"""Read source files from the working tree and from an earlier commit."""
import fnmatch
import subprocess

from tools.pci_exclusions import unread


SUFFIXES = ('.py', '.js', '.mjs', '.cjs', '.ts', '.css', '.html', '.ps1', '.psm1', '.sh')
# (pattern, reason). Vendored libraries are in includes.zip and have none of the suffixes.
EXCLUDED = (('tests/data/*', 'fixtures and expected files'),)


def exclusion(path):
    """The reason why a source file is not measured, or None."""
    if unread(path):
        return 'may not be read (AGENTS.md)'
    return next((reason for pattern, reason in EXCLUDED if fnmatch.fnmatchcase(path, pattern)), None)


class Repository:
    def __init__(self, root, run=subprocess.run):
        self.root, self._run = root, run

    def _git(self, *arguments):
        result = self._run(['git', '-C', str(self.root), *arguments], capture_output=True, encoding='utf-8')
        if result.returncode:
            raise RuntimeError(f'git {arguments[0]} failed: {result.stderr.strip()}')
        return result.stdout

    def source_paths(self):
        """Source files that Git knows or would add. Excluded ones are included."""
        listed = self._git('ls-files', '-z', '--cached', '--others', '--exclude-standard').split('\0')
        return sorted({path for path in listed if path.endswith(SUFFIXES) and (self.root / path).is_file()})

    def read(self, path):
        return (self.root / path).read_text(encoding='utf-8-sig')

    def require_commit(self, commit):
        """A shallow checkout may not have the commit. Comparing with nothing must not look like a pass."""
        if not commit:
            raise RuntimeError('No commit to compare the baseline with. The CI sets RATCHET_BASE')
        self._git('cat-file', '-e', commit + '^{commit}')

    def read_at(self, commit, path):
        """The text of a file in a commit, or None if it was not there."""
        if not self._git('ls-tree', '--name-only', commit, '--', path).strip():
            return None
        return self._git('show', f'{commit}:{path}').removeprefix('\ufeff')

    def renamed_since(self, commit):
        """{old path: new path} for files that Git recognizes as renamed."""
        fields = self._git('diff', '-z', '-M', '--diff-filter=R', '--name-status', commit).split('\0')
        return dict(zip(fields[1::3], fields[2::3]))
