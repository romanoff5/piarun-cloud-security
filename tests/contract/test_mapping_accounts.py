"""Every synthetic account goes through the model and back without a difference, in both formats."""
import dataclasses
import functools
import importlib
import json

import pytest

from piarun.contracts import from_schema_1, read_javascript, read_sqlite, to_schema_1, write_javascript, write_sqlite
from piarun.model import FindingStatus
from piarun.report.security_report import export
from tests.contract import adapter_current as scanner
from tests.contract.accounts import databases, network
from tests.contract.aws_account import SyntheticAccount
from tests.contract.canonical import findings_of, inventory, load, status_of
from tests.contract.comparison import compare
from tests.contract.mapping import is_expected, strict
from tests.contract.other_accounts import azure_storage_account, gcp_bucket
from tests.contract.rule_cases import RefusingAccount
from tests.contract.schema import schema_problems


GROUPS = ('iam', 'network', 'edge', 's3', 'databases', 'trails', 'messaging')
KINDS = ('good', 'bad', 'refused')


def scan_group(folder, group, kind):
    module = importlib.import_module('tests.contract.cases.' + group)
    account = RefusingAccount(module.REFUSED) if kind == 'refused' else SyntheticAccount(getattr(module.account, kind)())
    return scanner.scan_aws(account, module.account.SERVICES, folder, **getattr(module.account, 'OPTIONS', {}))


def scan_azure(folder):
    accounts = [azure_storage_account(name, https_only=value) for name, value in (('a', None), ('b', False), ('c', True))]
    return scanner.scan_azure_storage(accounts, folder)


def scan_gcp(folder):
    return scanner.scan_gcp_storage([gcp_bucket('plain', versioning=False), gcp_bucket('kept')], folder)


def scan_with_exceptions(folder):
    results = scan_group(folder, 'databases', 'bad').results()
    accepted = {rule: finding['items'][:1] for service, rule, finding in findings_of(results) if service == 'rds'}
    exceptions = folder / 'accepted.js'
    exceptions.write_text('exceptions =\n' + json.dumps({'rds': accepted}), encoding='utf-8')
    return scanner.replay(folder, exceptions=str(exceptions))


def scan_and_update(folder):
    scanner.scan_aws(SyntheticAccount(databases.bad()), databases.SERVICES, folder)
    return scanner.scan_aws(SyntheticAccount(network.bad()), network.SERVICES, folder, update=True,
                            **getattr(network, 'OPTIONS', {}))


REPORTS = {**{f'{group}-{kind}': functools.partial(scan_group, group=group, kind=kind) for group in GROUPS for kind in KINDS},
           'azure': scan_azure, 'gcp': scan_gcp, 'exceptions': scan_with_exceptions, 'update': scan_and_update}


@pytest.fixture(scope='module')
def report(tmp_path_factory):
    @functools.cache
    def run(name):
        return load(REPORTS[name](tmp_path_factory.mktemp(name)).results_file())

    return run


@pytest.mark.parametrize('name', REPORTS)
def test_there_and_back_in_both_formats(report, tmp_path, name):
    """The files are written by today's product, and what piarun writes is read by it."""
    before = report(name)
    text, database = tmp_path / 'text.js', tmp_path / 'database.db'
    text.write_text('scoutsuite_results =\n' + json.dumps(before), encoding='utf-8')
    scanner.write_sqlite(database, before)
    for path, read, write, result_format in ((text, read_javascript, write_javascript, 'json'),
                                             (database, read_sqlite, write_sqlite, 'sqlite')):
        saved = read(path)
        write(path, saved.results, saved.carried)
        after = scanner.read_results(path, result_format)
        assert compare(before, after) == []
        assert strict(after) == strict(before)
        assert read(path).results == saved.results


@pytest.mark.parametrize('name', REPORTS)
def test_the_model_explains_the_report(report, name):
    """Carried fields would hide a mistake of the mapping, so every contradiction has to be a known one."""
    unexpected = [found for found in from_schema_1(report(name)).carried.corrections() if not is_expected(*found)]
    assert unexpected == []


@pytest.mark.parametrize('name', REPORTS)
def test_nothing_of_the_inventory_is_only_carried(report, name):
    """Everything that a service has beside findings and filters is a resource or a setting of the model."""
    services = report(name)['services']
    alone = to_schema_1(dataclasses.replace(from_schema_1(report(name)).results, findings=()))['services']
    for service, tree in services.items():
        fields = {field: value for field, value in (tree or {}).items() if field not in ('findings', 'filters')}
        assert strict(fields) == strict({field: alone[service][field] for field in fields}), service


@pytest.mark.parametrize('name', REPORTS)
def test_the_model_is_never_more_optimistic(report, name):
    before = report(name)
    results = from_schema_1(before).results
    assert not results.is_complete or before['collection_status']['complete']
    found = {(finding.service, finding.rule_id): finding for finding in results.findings}
    assert len(found) == len(list(findings_of(before))) > 0
    clean = {FindingStatus.SECURE, FindingStatus.NOT_APPLICABLE}
    for service, rule, finding in findings_of(before):
        model = found[service, rule]
        assert len(model.flagged) == finding['flagged_items']
        assert len(model.excepted) == len(finding.get('excepted_items') or [])
        assert model.status not in clean or status_of(finding) in ('passed', 'not_applicable'), rule


@pytest.mark.parametrize('name', REPORTS)
def test_the_model_alone_is_a_valid_report(report, name):
    """Without the carried fields: resources, items, levels and gaps are still there, and nothing becomes clean."""
    before = report(name)
    results = from_schema_1(before).results
    after = to_schema_1(results)
    assert schema_problems(after) == [] and from_schema_1(after).results == results
    assert flagged_rows(after) == flagged_rows(before)
    # Regions without resources, and the graph that is computed from the inventory, are no resources of the model.
    derived = {('resource', 'regions'), ('resource', 'nodes'), ('resource', 'edges')}
    left = [found for found in compare(before, after) if found.record[:1] + found.record[3:4] not in derived
            and not is_renamed(found, before, after) and not (found.record[0] == 'finding' and found.after[1] == 'incomplete')]
    assert left == []


def flagged_rows(payload):
    """What the exports of today's product say about flagged items."""
    return sorted((row['rule_id'], row['level']) for row in scanner.export_rows(payload) if row['status'] == 'flagged')


def is_renamed(found, before, after):
    """An item of a Region is described by the name of the Region, which a Region without resources does not have."""
    paths = [sorted(finding['items']) for payload in (before, after) for _, rule, finding in findings_of(payload)
             if rule == found.record[2]]
    return found.record[0] == 'item' and paths[0] == paths[1]


@pytest.mark.parametrize('name', REPORTS)
def test_everything_with_an_arn_is_a_resource_of_the_model(report, name):
    before = report(name)
    arns = {resource.arn for resource in from_schema_1(before).results.inventory.resources}
    assert arns >= {row[3] for row in _named(before) if row[1] != '[]' and row[3].startswith('arn:')} - _graph(before)


def _named(payload):
    return [row for service, tree in payload['services'].items() for row in inventory(tree, [service])]


def _graph(payload):
    return {row[3] for row in _named(payload) if row[1] in ('nodes', 'edges')}


@pytest.mark.parametrize('name', REPORTS)
def test_every_account_becomes_a_file_for_security_report(report, tmp_path, name):
    """export() checks the file itself. Here every rule must be in it once: with its flagged items, or as a number."""
    path = tmp_path / 'results.js'
    path.write_text('scoutsuite_results =\n' + json.dumps(report(name)), encoding='utf-8')
    found = export(path, tmp_path / 'out.json').submission
    flagged = {rule: finding for _, rule, finding in findings_of(report(name)) if finding['items']}
    assert {row['rule_id'] for row in found.findings} == set(flagged)
    for row in found.findings:
        texts = '\n'.join(resource['observed'] for resource in row['resources'])
        assert all(item.rpartition('.')[2] in texts for item in flagged[row['rule_id']]['items'])
    numbers = {name: number for name, number in found.scan['excluded'].items() if name != 'unknown_item_count'}
    assert sum(numbers.values()) + len(flagged) == len(list(findings_of(report(name))))
    assert found.scan['complete'] is report(name)['collection_status']['complete']
