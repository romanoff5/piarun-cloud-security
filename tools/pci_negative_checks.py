"""Break each PCI rule on purpose and see that its gate notices. Writes the results as a table.

Works in a clone in a temporary folder, which it deletes. The repository itself is only read.
Needs the interpreter with the lint tools (flake8, mccabe, cognitive_complexity, tree-sitter with its JavaScript grammar).
"""
import argparse
import collections
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.negative.code_cases import boundary_cases, ledger_cases, ratchet_cases  # noqa: E402
from tools.negative.line_cases import line_cases  # noqa: E402

# The commands of the CI. Tests in tests/ run the first two.
GATES = {'boundaries': ('tools/pci_boundaries.py',), 'ledger': ('tools/pci_ledger.py',),
         'ratchet': ('tools/architecture_ratchet.py', 'check', '--base', 'HEAD'),
         'lines': ('tools/pci_inherited_lines.py', 'check', '--base', 'HEAD')}
CASES = (boundary_cases, ledger_cases, ratchet_cases, line_cases)


class DisposableClone:
    """A clone that may be damaged. Nothing here runs Git in the repository it comes from, except to read it."""

    def __init__(self, source, folder):
        self.root = Path(folder) / 'clone'
        subprocess.run(['git', 'clone', '--quiet', '--no-hardlinks', '-c', 'core.autocrlf=false', str(source), str(self.root)],
                       check=True)

    def git(self, *arguments):
        done = subprocess.run(['git', '-c', 'user.name=test', '-c', 'user.email=test@invalid', *arguments], cwd=self.root,
                              check=True, capture_output=True, text=True, encoding='utf-8')
        return done.stdout.strip()

    def edit(self, edits):
        for name, change in edits.items():
            path = self.root / name
            if change is None:
                path.unlink(missing_ok=True)
                continue
            text = change(path.read_bytes().decode('utf-8')) if callable(change) else change
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode('utf-8'))

    def reset(self):
        self.git('reset', '--quiet', '--hard')
        self.git('clean', '-fdqx')

    def run(self, *command):
        """(exit code, output)"""
        done = subprocess.run([sys.executable, '-B', '-W', 'ignore', *command], cwd=self.root, capture_output=True, text=True,
                              encoding='utf-8', errors='replace')
        return done.returncode, done.stdout + done.stderr


def noticed(case, code, output):
    """Whether the gate said what it had to say, and failed or passed as it should."""
    first = next(iter(case.edits), '')
    lines = [line for line in output.splitlines() if case.message in line and (case.alone or first in line)]
    return bool(lines) and (code == 0) == case.passes


def groups(cases):
    """Cases that share one run, then each other case by itself."""
    together = [case for case in cases if not case.alone]
    return ([together] if together else []) + [[case] for case in cases if case.alone]


def run_gate(clone, gate, cases):
    """Rows of the table: the untouched code first, which must pass."""
    code, output = clone.run(*GATES[gate])
    yield gate, 'control', 'unchanged code', 'passes', '', 'yes' if code == 0 else 'NO: ' + output[-300:]
    for group in groups(cases):
        for case in group:
            clone.edit(case.edits)
        code, output = clone.run(*GATES[gate], *group[0].arguments)
        clone.reset()
        for case in group:
            good = noticed(case, code, output)
            yield (gate, 'counterexample' if case.passes else case.kind, case.name, 'passes' if case.passes else 'fails',
                   case.message, 'yes' if good else 'NO: ' + output[-300:])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--gate', choices=GATES, action='append')
    parser.add_argument('--output', type=Path, help='file for the table')
    options, rows = parser.parse_args(), []
    cases = [case for source in CASES for case in source() if case.gate in (options.gate or GATES)]
    with tempfile.TemporaryDirectory(prefix='pci-negative-', ignore_cleanup_errors=True) as folder:
        clone = DisposableClone(ROOT, folder)
        for gate in options.gate or GATES:
            for row in run_gate(clone, gate, [case for case in cases if case.gate == gate]):
                rows.append(row)
                if row[-1] != 'yes':
                    print(*row, sep=' | ')
        print('commit', clone.git('rev-parse', 'HEAD'))
    if options.output:
        with options.output.open('w', encoding='utf-8', newline='') as file:
            writer = csv.writer(file, lineterminator='\n')
            writer.writerows([('gate', 'kind', 'case', 'expected', 'message', 'as expected'), *rows])
    for (gate, kind), number in sorted(collections.Counter(row[:2] for row in rows).items()):
        print(f'{gate}, {kind}: {number}')
    return int(any(row[-1] != 'yes' for row in rows))


if __name__ == '__main__':
    sys.exit(main())
