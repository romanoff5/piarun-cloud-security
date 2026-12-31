"""E-91: no rule and no ruleset names an old version of a CIS benchmark. The current ones are in ticket 116."""
import json

import pytest

from ScoutSuite.bridge.rulesets import Ruleset
from tests.fixtures import RULE_PROVIDERS, rules_folder, shipped_rules


CURRENT = {'CIS Amazon Web Services Foundations': '7.1.0', 'CIS Microsoft Azure Foundations': '7.0.0',
           'CIS Google Cloud Platform Foundations': '5.0.1', 'CIS GKE Benchmark': '2.1.0'}


def test_no_rule_names_an_old_version():
    named = [(path.name, one) for path in shipped_rules('findings')
             for one in json.loads(path.read_text(encoding='utf-8')).get('compliance') or ()]
    assert [(file, one) for file, one in named if one['version'] != CURRENT.get(one['name'])] == []


def test_the_only_ruleset_for_a_benchmark_is_the_current_one_of_aws():
    found = [(provider, path.stem) for provider in RULE_PROVIDERS for path in rules_folder(provider).glob('rulesets/cis*')]
    assert found == [('aws', 'cis-foundations-7.1.0-partial')]


@pytest.mark.parametrize('provider, name', [('aws', 'cis-1.2.0'), ('azure', 'cis-1.2.0'), ('gcp', 'cis-1.1.0')])
def test_a_former_ruleset_is_an_error_and_no_other_ruleset(provider, name):
    with pytest.raises(FileNotFoundError):
        Ruleset(provider, name)
