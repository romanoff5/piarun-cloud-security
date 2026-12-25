"""PCI-02A: the functions of Google Cloud are reported with names and kinds, never with values (D-09)."""
import asyncio
import json
from types import SimpleNamespace

import pytest

import ScoutSuite.__main__  # noqa: F401  First: the start of the program prepares old Google libraries.
from ScoutSuite.providers.gcp.resources.functions.functions_v1 import FunctionsV1
from ScoutSuite.providers.gcp.resources.functions.functions_v2 import FunctionsV2
from tests.fixtures import ROOT


PLANTED = 'AKIA' + 'SYNTHETIC0000000'[:16]  # The form of a key, and no key.
VARIABLES = {'UPLOAD_KEY': PLANTED, 'STAGE': 'synthetic-stage-value'}


def raw(version, variables):
    common = {'name': 'projects/p/locations/l/functions/one', 'updateTime': 't', 'bindings': [], 'labels': {}}
    if version == 'v2':
        return {**common, 'state': 'ACTIVE', 'serviceConfig': {'environmentVariables': variables}}
    return {**common, 'status': 'ACTIVE', 'versionId': '1', 'runtime': 'python314', 'availableMemoryMb': 256, 'timeout': '60s',
            'dockerRegistry': 'ARTIFACT_REGISTRY', 'ingressSettings': 'ALLOW_ALL', 'environmentVariables': variables}


def collect(version, variables):
    async def functions(_):
        return [raw(version, variables)]

    facade = SimpleNamespace(functions=SimpleNamespace(get_functions_v1=functions, get_functions_v2=functions))
    collected = {'v1': FunctionsV1, 'v2': FunctionsV2}[version](facade, 'p')
    asyncio.run(collected.fetch_all())
    return next(iter(collected.values()))


@pytest.mark.parametrize('version', ['v1', 'v2'])
def test_values_are_not_kept(version):
    function = collect(version, VARIABLES)
    text = json.dumps(function)
    assert PLANTED not in text and 'synthetic-stage-value' not in text
    assert set(function['environment_variables']) == set(VARIABLES)
    assert function['environment_variables_secrets'] == ['AWS key in UPLOAD_KEY'] and function['name'] == 'one'


@pytest.mark.parametrize('version', ['v1', 'v2'])
@pytest.mark.parametrize('variables', [{}, {'STAGE': 'test'}])
def test_functions_without_a_match_stay_clean(version, variables):
    assert collect(version, variables)['environment_variables_secrets'] == []


@pytest.mark.parametrize('version', ['v1', 'v2'])
def test_the_rule_still_reads_this_field(version):
    path = f'ScoutSuite/providers/gcp/rules/findings/functions-{version}-environment-variables-secrets.json'
    rule = json.loads((ROOT / path).read_text(encoding='utf-8'))
    assert rule['conditions'][1][0].endswith('.environment_variables_secrets') and rule['conditions'][1][1] == 'notEmpty'
