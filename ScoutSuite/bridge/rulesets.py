"""The ruleset of a scan: which file it is, its profile, and its rules as piarun reads them."""
import datetime
import json
from pathlib import Path
from types import SimpleNamespace

import piarun
from piarun.contracts.json_text import thaw
from piarun.rules import DeclaredRule, RangeFiles, RuleFolder, RulesetReader
import ScoutSuite
from ScoutSuite.core import console
from ScoutSuite.core.fs import read_ip_ranges
from ScoutSuite.core.policy_profiles import check_profile
from ScoutSuite.utils import format_service_name


PACKAGE = Path(ScoutSuite.__file__).parent
FROM_THE_USER = 'ip-ranges-from-args'  # The name that rules use for the address ranges of the option --ip-ranges.


def rules_folder(provider):
    """In piarun, if the rules of this provider are there already."""
    own = Path(piarun.__file__).parent / 'providers' / provider / 'rules'
    return own if own.is_dir() else PACKAGE / 'providers' / provider / 'rules'


def ruleset_file(folder, name=None, environment='default'):
    """The file that a user means: a path, or the name of a ruleset of the product with or without ".json".

    Without a name it is the default ruleset. If the product has a ruleset for this environment, the user is asked.
    """
    if not name:
        own = folder / f'rulesets/ruleset-{environment}.json'
        question = f'A ruleset whose name matches your environment name was found in {own.name}. ' \
                   'Would you like to use it instead of the default one'
        found = environment != 'default' and own.is_file() and console.prompt_yes_no(question)
        return own if found else folder / 'rulesets/default.json'
    places = [Path(name), folder / name, folder / 'rulesets' / name, folder / 'rulesets' / f'{name}.json']
    return next((place for place in places if place.is_file()), places[0])


class Ruleset:
    """rules: what to evaluate. A scan may take some of them out before it starts. kind: "findings" or "filters".

    Raises PolicyProfileError for a profile that nobody can apply, and an error for a file that cannot be read.
    """

    def __init__(self, provider, name=None, environment='default', ip_ranges=(), kind='findings'):
        folder = rules_folder(provider)
        self.provider, self.file = provider, ruleset_file(folder, name, environment)
        console.print_debug(f'Loading ruleset {self.file}')
        content = json.loads(self.file.read_text(encoding='utf-8'))
        check_profile(content)
        self.name = self.file.name.removesuffix('.json')
        self.profile_id, self.profile_version = content.get('profile_id'), content.get('profile_version')
        self.policy_thresholds, self.benchmark = content.get('policy_thresholds', {}), content.get('benchmark')
        self.control_mappings = content.get('control_mappings', {})
        now = datetime.datetime.now(datetime.timezone.utc)
        own = [entry for file in ip_ranges for entry in read_ip_ranges(file)]
        ranges = RangeFiles(RuleFolder([PACKAGE / 'data']), {FROM_THE_USER: {'prefixes': own}}, now)
        found = RulesetReader(RuleFolder([folder]), ranges, now, kind).read(content, self.name)
        self.about, self.rules, self.problems, self.gaps = found.about, found.rules, found.problems, found.gaps

    def report_problems(self):
        """A rule that nobody can evaluate is an error, and everything else a warning."""
        for problem in self.problems:
            say = console.print_error if problem.rule else console.print_warning
            say(f'{problem.file}: {problem.message}')
        for rule in self.rules:
            if not isinstance(rule, DeclaredRule):
                console.print_error(f'{rule.id}: this rule cannot be evaluated')


def as_the_scanner_sees_it(rule):
    """A rule of piarun with the names that classifiers and report of the scanner ask for."""
    fields = thaw(rule.fields)
    return SimpleNamespace(**{
        **fields, 'filename': rule.file, 'args': list(rule.arguments), 'key': rule.id, 'level': rule.level.value,
        'service': format_service_name(rule.service)})
