"""The catalogue of AWS services gives the program the same services, menu and names as the lists before it."""
import json
import sys
from types import SimpleNamespace

import pytest

from piarun.providers.aws import catalogue
from piarun.providers.aws.catalogue.classes import CLASSES, FACADES
from piarun.providers.aws.catalogue.menu import menu
from ScoutSuite.bridge.aws_catalogue import installed_class
from ScoutSuite.providers.aws import services as program
from ScoutSuite.providers.aws.provider import AWSProvider
from tests.fixtures import DATA


# Made with the lists that the catalogue replaced (ticket 31). A service that came later is not in it and needs no entry.
RECORD = json.loads((DATA / 'aws-catalogue.json').read_text(encoding='utf-8'))


def credentials():
    """Of an account that answers only who is asking."""
    identity = {'Arn': 'arn:aws:iam::111111111111:user/synthetic', 'Account': '111111111111'}
    return SimpleNamespace(session=SimpleNamespace(client=lambda *_, **__: SimpleNamespace(
        get_caller_identity=lambda: identity)))


def full_name(kind):
    return f'{kind.__module__}.{kind.__qualname__}'


def test_a_scan_has_the_same_services_in_the_same_order():
    scanned = vars(program.AWSServicesConfig(credentials()))
    assert [name for name in scanned if name != 'credentials'] == list(CLASSES)
    assert [name for name in CLASSES if name in RECORD['services']] == RECORD['services']
    assert {name: full_name(type(scanned[name])) for name in RECORD['services']} == RECORD['collectors']
    assert {name: full_name(FACADES[name][0]) for name in RECORD['facades']} == RECORD['facades']


def test_every_service_has_a_file_and_classes():
    assert set(catalogue.services()) == set(CLASSES)


def test_the_menu_is_the_same():
    expected = RECORD['menu']
    for group in expected.values():
        for service in group.values():
            for entry in service.get('resources', {}).values():
                entry.pop('no_exceptions', None)  # Nothing read it.
                entry.setdefault('cols', 2)  # What the pages take if it is missing.
    present = {group: {name: entry for name, entry in entries.items() if name in expected[group]}
               for group, entries in menu().items()}
    assert present == expected
    assert 'codebuild' not in {name for group in menu().values() for name in group}


def test_a_provider_shows_the_menu_and_knows_the_names_of_the_sdk():
    provider = AWSProvider(credentials=credentials(), profile=None, services=['sns', 'sqs'])
    assert provider.metadata == menu() and provider.service_list == ['sns', 'sqs']
    assert (provider.account_id, provider.partition, provider.get_report_name()) == ('111111111111', 'aws', 'aws-111111111111')
    assert provider.COLLECTION_SCOPE_ALIASES['kafka'] == 'msk'


def test_operations_belong_to_the_service_that_has_them():
    for service in catalogue.services().values():
        for name in service.operations:
            assert service.name in catalogue.services_of(name), name
        assert set(service.probes) <= set(service.operations)
        assert set(service.also_needs) <= set(catalogue.operations()) - set(service.operations)
        assert service.part_of is None or service.part_of in catalogue.services()
        assert {*service.hidden_resources, *service.details_only} <= set(service.resources)


@pytest.mark.parametrize('name, expected', [
    ('lambda', {'awslambda'}), ('account', {'organizations'}), ('ec2', {'ec2', 'vpc'}), ('sns', {'sns'}),
    ('ec2:DescribeVpcs', {'ec2', 'vpc', 'elb', 'elbv2', 'rds', 'redshift'}), ('unknown', {'unknown'})])
def test_a_name_of_the_sdk_leads_to_the_services_that_need_it(name, expected):
    assert catalogue.services_of(name) == expected


def test_an_operation_of_two_services_is_an_error(monkeypatch):
    one = {'sns:ListTopics': {'sns:ListTopics': 'List'}}
    twice = {name: catalogue.Service(name, operations=one) for name in ('a', 'b')}
    monkeypatch.setattr(catalogue, 'services', lambda: twice)
    catalogue.operations.cache_clear()
    try:
        with pytest.raises(ValueError, match='sns:ListTopics'):
            catalogue.operations()
    finally:
        catalogue.operations.cache_clear()


def test_a_private_collector_replaces_the_public_one(monkeypatch):
    class ECS:
        def __init__(self, facade):
            self.facade = facade

    prefix = 'ScoutSuite.providers.aws.resources.private_ecs'
    monkeypatch.setitem(sys.modules, prefix, SimpleNamespace(__path__=[]))
    monkeypatch.setitem(sys.modules, prefix + '.base', SimpleNamespace(ECS=ECS))
    monkeypatch.setattr(program, 'COLLECTORS', program._collectors())
    scanned = vars(program.AWSServicesConfig(credentials()))
    assert type(scanned['ecs']) is ECS and type(scanned['eks']) is CLASSES['eks'].collector
    assert [name for name in scanned if name != 'credentials'] == list(CLASSES)


def test_a_private_module_that_does_not_load_is_not_hidden(monkeypatch, tmp_path):
    (tmp_path / 'synthetic_private').mkdir()
    (tmp_path / 'synthetic_private/base.py').write_text('import synthetic_missing_module', encoding='utf-8')
    monkeypatch.syspath_prepend(tmp_path)
    assert installed_class('synthetic_absent.base', 'Any') is None
    with pytest.raises(ModuleNotFoundError, match='synthetic_missing_module'):
        installed_class('synthetic_private.base', 'Any')
