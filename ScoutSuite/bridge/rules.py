"""The ruleset of the scan for the reader of piarun: its files, address ranges and the time."""
import datetime
import json
from pathlib import Path

from piarun.rules import RangeFiles, RuleFolder, RulesetReader
import ScoutSuite
from ScoutSuite.core import console
from ScoutSuite.core.fs import read_ip_ranges
from ScoutSuite.core.rule import ip_ranges_from_args


DATA = Path(ScoutSuite.__file__).parent / 'data'


def read_ruleset(ruleset, ip_ranges):
    """ruleset: as the scanner has found and checked it. Raises an error if its file cannot be read."""
    now = datetime.datetime.now(datetime.timezone.utc)
    own = [entry for name in ip_ranges for entry in read_ip_ranges(name)]
    ranges = RangeFiles(RuleFolder([DATA]), {ip_ranges_from_args: {'prefixes': own}}, now)
    reader = RulesetReader(RuleFolder([Path(ruleset.rules_data_path)]), ranges, now)
    found = reader.read(json.loads(Path(ruleset.filename).read_text(encoding='utf-8')), ruleset.name)
    for problem in found.problems:
        console.print_warning(f'{problem.file}: {problem.message}')
    return found
