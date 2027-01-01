"""Compare the AWS rules of the working folder with those of an earlier commit: the same data, the same engine, other rule files.

Fails for every difference that tests/data/rule-differences.json does not name, and for a rule that no data decides both ways.
It prints the names of rules and the kind of a difference. --details also prints both sides, so whoever writes rule texts
without knowledge of the former ones leaves it out. The meaning is in .scratch/pci-06/spec.md, "Comparison before and after".
"""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import pci_git  # noqa: E402

REFERENCE = 'c1112d05db200b3b2cd8f92e3795a7f89f138754'
RULES = 'piarun/providers/aws/rules/'
FORMER = 'ScoutSuite/providers/aws/rules/'  # Until ticket 38.


def export(commit, folder):
    """Writes the rule files of a commit into a folder."""
    try:
        files = {path: blob for path, blob in pci_git.tree(commit).items() if path.startswith((RULES, FORMER))}
    except subprocess.CalledProcessError as error:
        raise SystemExit(f'{commit} is not in this clone. Fetch it first.') from error
    if not files:
        raise RuntimeError(f'{commit} has no AWS rules')
    content = pci_git.read_blobs(files.values())
    for path, blob in files.items():
        target = folder / path.removeprefix(RULES).removeprefix(FORMER)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content[blob])
    return folder


def _undecided(everything):
    found = everything.undecided(ROOT / RULES)
    known = {name: outcomes for name, (outcomes, _) in everything.UNDECIDED.items()}
    return [f'{name}: no data shows {", ".join(sorted(found.get(name, ()))) or "what the list names"}'
            for name in sorted({*found, *known}) if found.get(name) != known.get(name)]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--before', default=REFERENCE, help='commit with the rules to compare with')
    parser.add_argument('--without-accounts', action='store_true', help='made-up data only, which is faster')
    parser.add_argument('--details', action='store_true', help='print both sides of each difference')
    parser.add_argument('--entries', action='store_true', help='print the entries for the list, without reason and decision')
    options, started = parser.parse_args(), time.monotonic()
    with tempfile.TemporaryDirectory(prefix='rules-') as folder:
        before = export(options.before, Path(folder))
        import conftest  # noqa: F401  From here on, its offline guard forbids processes, the network and credentials.
        from tests.rule_comparison import approved, everything
        accounts = {'accounts': ()} if options.without_accounts else {}
        result = everything.compare_folders(before, ROOT / RULES, **accounts)
        # Without the accounts there are fewer differences than approved ones, so the list cannot be checked.
        found = [] if options.without_accounts else approved.problems(result.differences, approved.read())
        found += _undecided(everything)
    if options.details:
        print(*result.differences, sep='\n')
    if options.entries or options.without_accounts:
        print(*(approved.entry(*group, ones) for group, ones in approved.grouped(result.differences).items()), sep='\n')
    print(*found, f'Rules: {len(result.compared)} changed since {options.before[:9]}, {len(result.differences)} differences, '
          f'{len(found)} problems, {time.monotonic() - started:.1f} s', sep='\n')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
