"""Reusable checks of piarun.report.Report."""
import tempfile
from pathlib import Path

from piarun.model import Inventory, Outcome, Results, Run
from tests.contract.model_samples import ACCOUNT, bucket, finding, gap
from tests.contract.suite import problems_of


def sample_results(*outcomes, gaps=()):
    inventory = Inventory(tuple(bucket(f'bucket-{number}') for number in range(len(outcomes))), tuple(gaps))
    found = finding(*outcomes, gaps=inventory.gaps_of('s3'))
    return Results(ACCOUNT, Run('2026-12-25 10:00:00+0000', '1', 'default'), ('s3',), inventory, (found,))


SAMPLES = {'secure': sample_results(Outcome.SECURE), 'flagged': sample_results(Outcome.INSECURE, Outcome.UNKNOWN),
           'incomplete': sample_results(Outcome.SECURE, gaps=[gap(reason='SyntheticReason')])}


class ReportChecks:
    def __init__(self, report):
        self.report = report

    def written(self, results):
        """{name: bytes} of the files that the report names, after a check that there are no others."""
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            paths = self.report.write(results, folder)
            if {path.resolve() for path in paths} != {path.resolve() for path in folder.rglob('*') if path.is_file()}:
                raise ValueError('other files than it returns')
            return {path.relative_to(folder).as_posix(): path.read_bytes() for path in paths}

    def text(self, name):
        return b'\n'.join(self.written(SAMPLES[name]).values()).decode('utf-8')

    def writes_files(self):
        return all(self.written(results) for results in SAMPLES.values())

    def repeatable(self):
        return all(self.written(results) == self.written(results) for results in SAMPLES.values())

    def shows_what_is_open(self):
        flagged, incomplete = self.text('flagged'), self.text('incomplete')
        return all(part in flagged for part in ('bucket-0', 'bucket-1', 'unknown')) and 'SyntheticReason' in incomplete

    def tells_incomplete_from_secure(self):
        return self.text('secure') != self.text('incomplete')

    def fails_openly(self):
        with tempfile.TemporaryDirectory() as name:
            try:
                self.report.write(SAMPLES['secure'], Path(name) / 'missing')
            except OSError:
                return not any(Path(name).iterdir())
        return False


def report_problems(report):
    checks = ReportChecks(report)
    return problems_of({
        'writes the files it names, and no others': checks.writes_files,
        'the same results give the same files': checks.repeatable,
        'shows flagged items, unknown items and gaps': checks.shows_what_is_open,
        'incomplete does not look like secure': checks.tells_incomplete_from_secure,
        'a report that cannot be written fails openly': checks.fails_openly,
    })
