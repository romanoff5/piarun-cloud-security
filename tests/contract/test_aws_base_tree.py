"""How AWS modules build the inventory on their base: Regions, children, counts, gaps, clients and records of failures."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from piarun.providers.run_context import get_current_run_context
from tests.contract.aws_errors import denied, error as client_error
from tests.contract.test_aws_base import BASES, in_run

REGIONS = ('eu-west-1', 'us-east-1')


@pytest.fixture(params=BASES.values(), ids=list(BASES))
def base(request):
    return request.param


def tree_of(base, **options):
    """A service with instances, VPCs and settings. A part named in `broken` fails when it is created or read."""
    broken = options.pop('broken', {})

    def child(name, items):
        class Child(base.AWSResources):
            def __init__(self, facade, region):
                if broken.get(name) == 'created':
                    raise ValueError('synthetic')
                super().__init__(facade)
                self.region = region

            async def fetch_all(self):
                if broken.get(name) == 'read':
                    raise ValueError('synthetic')
                self.update({key: {'region': self.region} for key in items})
        return Child

    class Things(base.Regions):
        _children = [(child('instances', 'ab'), 'instances'), (child('vpcs', 'v'), 'vpcs'), (child('more', 'c'), 'instances')]

        def __init__(self, facade):
            super().__init__('things', facade)

    asked = []

    async def build_region_list(*arguments):
        asked.append(arguments)
        return list(REGIONS)

    things = Things(SimpleNamespace(build_region_list=build_region_list))
    _, gaps = in_run(lambda: things.fetch_all(**options), 'things')
    return things, gaps, asked


def test_every_region_has_its_children_and_counts(base):
    things, gaps, asked = tree_of(base, regions=['eu-west-1'], excluded_regions=['x'], partition_name='aws-cn')
    region = things['regions']['eu-west-1']
    assert list(things['regions']) == list(REGIONS) and gaps == [] and asked == [('things', ['eu-west-1'], ['x'], 'aws-cn')]
    assert (region['id'], region['region'], region['name']) == ('eu-west-1',) * 3
    assert region['instances'] == {key: {'region': 'eu-west-1'} for key in 'abc'} and region['instances_count'] == 3
    assert (things['regions_count'], things['instances_count']) == (2, 6)


def test_vpcs_are_counted_for_a_region_but_not_for_the_service(base):
    things, _, _ = tree_of(base)
    assert things['regions']['eu-west-1']['vpcs_count'] == 1 and 'vpcs_count' not in things


@pytest.mark.parametrize('when', ['created', 'read'])
def test_a_child_that_fails_is_a_gap_and_the_others_are_there(base, when):
    things, gaps, _ = tree_of(base, broken={'instances': when})
    assert sorted(gaps) == [('failed', 'things', 'ResourceFetchFailed.instances', region) for region in REGIONS]
    assert set(things['regions']['eu-west-1']['instances']) == {'c'} and things['instances_count'] == 2


def test_the_children_of_a_resource(base):
    class Rule(base.AWSResources):
        def __init__(self, facade, region, group):
            super().__init__(facade)
            self.scope = region, group

        async def fetch_all(self):
            self[self.facade] = self.scope

    class Groups(base.AWSCompositeResources):
        _children = [(Rule, 'rules'), (Rule, None)]

        async def fetch_all(self):
            self.update({'g-1': {}, 'g-2': {}})
            await self._fetch_children_of_all_resources(
                resources=self, scopes={key: {'region': 'r', 'group': key} for key in self})

    groups = Groups('facade')
    _, gaps = in_run(groups.fetch_all)
    rule = {'facade': ('r', 'g-1')}
    assert groups['g-1'] == {'rules': rule, 'rules_count': 1, **rule}, 'a child without a name belongs to its parent'
    assert list(groups) == ['g-1', 'g-2'] and gaps == [] and isinstance(groups, base.AWSResources)


def test_a_facade_keeps_its_session(base):
    assert base.AWSBaseFacade('session').session == 'session' and base.AWSBaseFacade().session is None


def test_a_client_is_made_once_with_short_waits(base):
    session = Mock()

    async def action():
        return [base.AWSFacadeUtils.get_client('ec2', session, region) for region in ('r-1', 'r-1', 'r-2', None)]

    clients, _ = in_run(action)
    settings = session.client.call_args_list[0].kwargs['config']
    assert clients[0] is clients[1] and session.client.call_count == 3
    assert (settings.connect_timeout, settings.read_timeout) == (5, 30)
    assert settings.retries == {'mode': 'standard', 'total_max_attempts': 3}
    assert 'region_name' not in session.client.call_args_list[2].kwargs


def test_a_client_that_cannot_be_made_is_a_gap(base):
    async def action():
        return base.AWSFacadeUtils.get_client('ec2', Mock(client=Mock(side_effect=ValueError('synthetic'))), 'r')

    assert in_run(action) == (None, [('failed', 'ec2', 'ClientConstruction', None)])


@pytest.mark.parametrize('failure, status, reason', [
    (denied(), 'denied', 'ListThingsAccessDenied'), (client_error('InvalidAction'), 'unsupported', 'ListThingsInvalidAction'),
    (client_error('Throttling'), 'failed', 'ListThingsThrottling'), (KeyError('secret'), 'failed', 'ListThingsError')])
def test_a_failure_of_a_listing_has_its_code_and_no_message(base, failure, status, reason):
    async def action():
        base.AWSFacadeUtils.record_listing_failure('ec2', failure, 'ListThings', region='r')

    assert in_run(action)[1] == [(status, 'ec2', reason, 'r')]


def test_only_an_incomplete_list_of_another_service_is_a_gap(base):
    async def action():
        for items in ([], base.IncompleteList()):
            base.AWSFacadeUtils.record_incomplete('elb', items, 'DescribeVpcs', 'r')

    assert in_run(action)[1] == [('partial', 'elb', 'DescribeVpcsIncomplete', 'r')]


def test_every_answer_is_counted_by_operation(base):
    events, session = Mock(), Mock()
    session.client.return_value.meta.events = events

    async def action():
        base.AWSFacadeUtils.get_client('s3', session, 'r')
        observe = events.register.call_args.args[1]
        for status, parsed in ((200, {}), (403, {'Error': {'Code': 'AccessDenied'}}), (500, {'Error': {'Code': 'Oops'}}),
                               (404, {'Error': {'Code': 'NoSuchPublicAccessBlockConfiguration'}}),
                               (400, {'Error': {'Code': 'InvalidAction'}})):
            observe(http_response=Mock(status_code=status), parsed=parsed, event_name='after-call.s3.GetPublicAccessBlock')
        return get_current_run_context().aws_telemetry_snapshot()['api']['s3', 'r']['operations']['GetPublicAccessBlock']

    counts, _ = in_run(action)
    assert counts == {'success': 1, 'denied': 1, 'failed': 1, 'absent': 1, 'unsupported': 1}
