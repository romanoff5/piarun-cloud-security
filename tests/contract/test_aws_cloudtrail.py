"""CloudTrail as its collector delivers it, from answers that a test describes by hand."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.cloudtrail.base import CloudTrail
from tests.contract.aws_account import ACCOUNT, NOW, REGION, days_ago
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import collect

MANAGEMENT = {'EventSelectors': [{'ReadWriteType': 'All', 'IncludeManagementEvents': True, 'DataResources': []}]}
EVERY_BUCKET = {'EventSelectors': [{'ReadWriteType': 'All', 'IncludeManagementEvents': False, 'DataResources': [
    {'Type': 'AWS::S3::Object', 'Values': ['arn:aws:s3']}]}]}
RECORDING = {'IsLogging': True, 'LatestDeliveryTime': NOW, 'LatestCloudWatchLogsDeliveryTime': days_ago(0.1)}


def trail(name, **change):
    """A trail. A field with the value None is absent, as in the answers of AWS."""
    fields = {'Name': name, 'TrailARN': f'arn:aws:cloudtrail:{REGION}:{ACCOUNT}:trail/{name}', 'S3BucketName': 'logs',
              'HomeRegion': REGION, 'IncludeGlobalServiceEvents': True, 'IsMultiRegionTrail': True, 'IsOrganizationTrail': False,
              'LogFileValidationEnabled': True, **change}
    return {field: value for field, value in fields.items() if value is not None}


def collect_trails(*trails, **answers):
    """(service, trails by name, gaps, account)"""
    every = {'DescribeTrails': {'trailList': list(trails)}, 'GetTrailStatus': RECORDING, 'GetEventSelectors': MANAGEMENT, **answers}
    service, gaps, account = collect('cloudtrail', {'cloudtrail:' + name: answer for name, answer in every.items()}, finalize=True)
    found = service['regions'][REGION]['trails']
    assert all(key == get_non_provider_id(item['name']) for key, item in found.items())
    return service, {item['name']: item for item in found.values()}, gaps, account


def test_a_trail_with_its_status_and_selectors():
    service, found, gaps, account = collect_trails(trail('main', KmsKeyId='key-1', S3KeyPrefix='all'))
    main, raw = found['main'], trail('main')
    assert gaps == [] and account.messages == 0 and service['regions'][REGION]['trails_inventory_status'] == 'complete'
    assert service['regions'][REGION]['root_write_event_history_status'] == 'complete'
    assert {name: main[name] for name in raw if name not in ('Name', 'S3BucketName')} == {
        name: value for name, value in raw.items() if name not in ('Name', 'S3BucketName')}
    assert main['arn'] == main['TrailARN'] and main['home_region'] == REGION and main['is_organization_trail'] is False
    assert main['bucket_id'] == get_non_provider_id('logs') and 'S3BucketName' not in main and 'scout_link' not in main
    assert main['KmsKeyId'] == 'key-1' and main['S3KeyPrefix'] == 'all' and main['IsLogging'] is True
    assert main['LatestCloudWatchLogsDeliveryTime'] == RECORDING['LatestCloudWatchLogsDeliveryTime']
    assert main['ManagementEventsEnabled'] is True and main['DataEventsEnabled'] is main['wildcard_data_logging'] is False
    assert main['selector_collection_status'] == 'success' and main['StopLoggingTime'] is None


def test_data_events_of_every_bucket():
    main = collect_trails(trail('main'), GetEventSelectors=EVERY_BUCKET)[1]['main']
    assert main['DataEventsEnabled'] is main['wildcard_data_logging'] is True and main['ManagementEventsEnabled'] is False


def test_settings_that_aws_leaves_out():
    main = collect_trails(trail('main', IsMultiRegionTrail=None, LogFileValidationEnabled=None, IsOrganizationTrail=None))[1]['main']
    assert main['IsMultiRegionTrail'] is main['LogFileValidationEnabled'] is False
    assert main['is_organization_trail'] is main['KmsKeyId'] is None


def test_a_trail_without_a_bucket_or_home_costs_no_other_trail():
    """X-62"""
    _, found, gaps, account = collect_trails(trail('a', S3BucketName=None), trail('b', HomeRegion=None), trail('c'))
    assert list(found) == ['a', 'b', 'c'] and gaps == [] and account.messages == 0
    assert found['a']['bucket_id'] is None and found['b']['home_region'] is None and 'scout_link' not in found['b']
    assert found['b']['IsLogging'] is found['c']['IsLogging'] is True and found['c']['bucket_id']


def test_a_trail_of_another_region_is_only_a_link():
    arn = f'arn:aws:cloudtrail:us-east-1:{ACCOUNT}:trail/world'
    service, found, gaps, _ = collect_trails(trail('world', HomeRegion='us-east-1', TrailARN=arn))
    key = get_non_provider_id('world')
    assert gaps == [] and found['world'] == {
        'name': 'world', 'arn': arn, 'TrailARN': arn, 'home_region': 'us-east-1', 'HomeRegion': 'us-east-1',
        'is_organization_trail': False, 'scout_link': f'services.cloudtrail.regions.us-east-1.trails.{key}'}
    assert service['IncludeGlobalServiceEvents'] is service['DuplicatedGlobalServiceEvents'] is False


def test_a_trail_of_one_other_region_is_whole():
    found = collect_trails(trail('far', HomeRegion='us-east-1', IsMultiRegionTrail=False))[1]
    assert found['far']['IsLogging'] is True and 'scout_link' not in found['far']


@pytest.mark.parametrize('trails, status, once, twice', [
    ([], RECORDING, False, False), ([trail('a')], RECORDING, True, False), ([trail('a'), trail('b')], RECORDING, True, True),
    ([trail('a'), trail('b', IncludeGlobalServiceEvents=False)], RECORDING, True, False),
    ([trail('a'), trail('b')], {'IsLogging': False}, False, False), ([trail('a'), trail('b')], denied(), None, None),
    # What AWS leaves out is unknown, unless the others are enough or it makes no difference (X-62).
    ([trail('a'), trail('b', IncludeGlobalServiceEvents=None)], RECORDING, True, None),
    ([trail('b', IncludeGlobalServiceEvents=None)], RECORDING, None, False),
    ([trail('b', IncludeGlobalServiceEvents=None)], {'IsLogging': False}, False, False),
    ([trail('b', IncludeGlobalServiceEvents=False)], denied(), False, False),
    ([trail('a'), trail('b'), trail('c', IncludeGlobalServiceEvents=None)], RECORDING, True, True),
    ([trail('a', HomeRegion=None)], RECORDING, None, False)])
def test_how_many_trails_record_global_services(trails, status, once, twice):
    service = collect_trails(*trails, GetTrailStatus=status)[0]
    assert service['IncludeGlobalServiceEvents'] is once and service['DuplicatedGlobalServiceEvents'] is twice


@pytest.mark.parametrize('problem, status', [(denied(), 'denied'), (error('Throttling'), 'failed')])
def test_a_failed_list_does_not_look_like_no_trails(problem, status):
    service, found, gaps, account = collect_trails(DescribeTrails=problem)
    assert found == {} and gaps == [(status, 'cloudtrail', 'DescribeTrails', None)] and account.messages == 1
    assert service['regions'][REGION]['trails_inventory_status'] == status
    assert service['IncludeGlobalServiceEvents'] is service['DuplicatedGlobalServiceEvents'] is None


@pytest.mark.parametrize('recording, once, twice', [(0, None, None), (1, True, None), (2, True, True)])
def test_a_region_whose_list_failed_can_have_any_number_of_trails(recording, once, twice):
    """X-66"""
    service = CloudTrail(SimpleNamespace(cloudtrail=SimpleNamespace(trail_inventory_status={REGION: 'complete', 'us-east-1': 'denied'})))
    trails = {str(number): {**trail(str(number)), 'IsLogging': True} for number in range(recording)}
    service['regions'] = {REGION: {'trails': trails}, 'us-east-1': {'trails': {}}}
    asyncio.run(service.finalize())
    assert service['IncludeGlobalServiceEvents'] is once and service['DuplicatedGlobalServiceEvents'] is twice


@pytest.mark.parametrize('operation, reason, unknown', [
    ('GetTrailStatus', 'TrailStatus', ('IsLogging', 'wildcard_data_logging')),
    ('GetEventSelectors', 'EventSelectors', ('DataEventsEnabled', 'ManagementEventsEnabled', 'wildcard_data_logging'))])
def test_a_refused_detail_is_unknown_and_the_trail_stays(operation, reason, unknown):
    _, found, gaps, account = collect_trails(trail('a'), trail('b'), **{operation: denied()})
    assert list(found) == ['a', 'b'] and gaps == [('denied', 'cloudtrail', reason, None)] and account.messages == 2
    assert all(item[field] is None for item in found.values() for field in unknown)
    assert ('LatestCloudWatchLogsDeliveryTime' in found['a']) is (operation != 'GetTrailStatus')


def test_writes_of_the_root_user():
    body = {'userIdentity': {'type': 'Root'}, 'eventType': 'AwsApiCall', 'readOnly': False, 'managementEvent': True}
    events = {'Events': [{'EventId': 'e-1', 'EventName': 'DeleteUser', 'EventSource': 'iam.amazonaws.com', 'EventTime': NOW,
                          'CloudTrailEvent': json.dumps(body)}]}
    service, _, gaps, _ = collect_trails(LookupEvents=events)
    event, = service['regions'][REGION]['root_write_events'].values()
    assert gaps == [] and event['name'] == 'DeleteUser' and event['event_source'] == 'iam.amazonaws.com'
    service, _, gaps, _ = collect_trails(LookupEvents=denied())
    assert gaps == [('denied', 'cloudtrail', 'LookupRootEvents', None)]
    assert service['regions'][REGION]['root_write_event_history_status'] == 'unknown'
