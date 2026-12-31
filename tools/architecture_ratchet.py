"""Keep the size and complexity limits of AGENTS.md: new code meets them, old code does not get worse.

check   compare the code with the baseline; with --base also the baseline with the one of an earlier commit. Never writes
update  write lower values into the baseline. It refuses higher ones
list    show violations, exceptions and files that are not measured

docs/architecture-ratchet.md explains the metrics and the exceptions.
"""
import argparse
import collections
import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.ratchet import allowances, metrics  # noqa: E402
from tools.ratchet.repository import Repository, exclusion  # noqa: E402


BASELINE, EXCEPTIONS = 'tools/ratchet/baseline.json', 'tools/ratchet/exceptions.json'


class Ratchet:
    def __init__(self, repository, today):
        self.repository = repository
        paths = repository.source_paths()
        self.excluded = collections.Counter(filter(None, map(exclusion, paths)))
        self.sources = {path: repository.read(path) for path in paths if not exclusion(path)}
        self.found = {(path, symbol, metric): value for path, text in self.sources.items()
                      for symbol, values in metrics.violations(path, text).items() for metric, value in values.items()}
        self.excepted, self.wrong_exceptions = allowances.read_exceptions(
            repository.read(EXCEPTIONS), today, lambda ticket: (repository.root / ticket).is_file())

    def baseline(self):
        return allowances.from_json(self.repository.read(BASELINE))

    def problems(self):
        missing = [f'The baseline does not cover: {language}. Run "update"'
                   for language in allowances.not_covered(self.repository.read(BASELINE))]
        return self.wrong_exceptions + missing + allowances.compare(self.baseline(), self.found, self.excepted)

    def followed(self, allowed, commit, needed):
        """Allowances of an earlier commit, at the places where their code is now."""
        renamed = self.repository.renamed_since(commit)
        allowed, present = allowances.rename(allowed, renamed), _contents(self.sources)
        former = {new: old for old, new in renamed.items()}
        # Only files that lost code: each one costs two calls of Git.
        lost = {path for path, symbol, _ in allowed if (path, symbol) not in present}
        old = {path: text for path in sorted(lost)
               if (text := self.repository.read_at(commit, former.get(path, path))) is not None}
        return allowances.relocate(allowed, needed, _contents(old), present)

    def allowed_at(self, text, commit):
        """The baseline `text` of a commit. For a language that it did not measure yet, the code of the commit is what is allowed.

        So a new language brings in the violations that were there, and no worse or new code with them.
        """
        former = {new: old for old, new in self.repository.renamed_since(commit).items()}
        suffixes = tuple(suffix for name in allowances.not_covered(text) for suffix in metrics.LANGUAGES[name])
        old = {former.get(path, path) for path in self.sources if suffixes and path.endswith(suffixes)}
        texts = {path: self.repository.read_at(commit, path) for path in sorted(old)}
        return allowances.from_json(text) | {
            (path, symbol, metric): value for path, source in texts.items() if source is not None
            for symbol, values in metrics.violations(path, source).items() if symbol for metric, value in values.items()}

    def loosened_since(self, commit):
        """Problems of the baseline against the one of a commit. The commit that introduces the baseline has none before it."""
        self.repository.require_commit(commit)
        before = self.repository.read_at(commit, BASELINE)
        if before is None:
            print(f'{commit} has no baseline yet')
            return []
        after = self.baseline()
        return allowances.loosened(self.followed(self.allowed_at(before, commit), commit, after), after)

    def update(self):
        path = self.repository.root / BASELINE
        new = self.found if not path.exists() else allowances.lowered(
            self.followed(self.allowed_at(self.repository.read(BASELINE), 'HEAD'), 'HEAD', self.found), self.found, self.excepted)
        path.write_text(allowances.to_json(new), encoding='utf-8', newline='\n')


def _contents(sources):
    return {(path, symbol): text for path, source in sources.items()
            for symbol, text in metrics.contents(path, source).items()}


def show(ratchet):
    for key, value in sorted(ratchet.found.items()):
        print(f'{allowances.describe(key)}: {value}')
    print('Violations:', dict(collections.Counter(metric for _, _, metric in ratchet.found)))
    print('Exceptions:', [allowances.describe(key) for key in ratchet.excepted])
    print('Not measured:', dict(ratchet.excluded))


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', nargs='?', choices=('check', 'update', 'list'), default='check')
    parser.add_argument('--base', help='commit whose baseline must not be loosened')
    options = parser.parse_args(arguments)
    ratchet = Ratchet(Repository(ROOT), datetime.date.today())
    if options.command != 'check':
        return ratchet.update() if options.command == 'update' else show(ratchet)
    problems = ratchet.problems() + (ratchet.loosened_since(options.base) if options.base is not None else [])
    print(*problems, f'Architecture ratchet: {len(ratchet.sources)} files, {len(problems)} problems', sep='\n')
    return 1 if problems else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, SyntaxError, ValueError) as error:
        sys.exit(f'Architecture ratchet: {error}')
