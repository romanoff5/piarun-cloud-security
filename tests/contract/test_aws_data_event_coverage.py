"""X-101, X-102: a trail records every data event of a service only if its selectors leave none out.

https://docs.aws.amazon.com/awscloudtrail/latest/APIReference/API_AdvancedFieldSelector.html, API_EventSelector.html and
API_PutEventSelectors.html: a trail records an event that matches any of its selectors.
"""
import pytest

from ScoutSuite.core.evidence.cloudtrail import classify_cloudtrail_data_coverage
from tests.contract.declared import evaluate, inventory_of, product_reader
from tests.contract.test_aws_cloudtrail import RECORDING, collect_trails, trail

S3, LAMBDA = 'AWS::S3::Object', 'AWS::Lambda::Function'


def basic(value='arn:aws:s3', kind=S3, **change):
    """A field with the value None is absent."""
    fields = {'ReadWriteType': 'All', 'IncludeManagementEvents': False,
              'DataResources': [{'Type': kind, 'Values': [value]}], **change}
    return {name: value for name, value in fields.items() if value is not None}


def advanced(kind=S3, **fields):
    """fields: a field to its operators. An underscore stands for the point in its name."""
    chosen = {'eventCategory': {'Equals': ['Data']}, 'resources_type': {'Equals': [kind]}, **fields}
    return {'FieldSelectors': [{'Field': name.replace('_', '.'), **how} for name, how in chosen.items()]}


def reading(answer, kind=S3):
    return advanced(kind, readOnly={'Equals': [answer]})


def everything_is_recorded(*selectors):
    name = 'AdvancedEventSelectors' if 'FieldSelectors' in selectors[0] else 'EventSelectors'
    main = collect_trails(trail('main'), GetEventSelectors={name: list(selectors)})[1]['main']
    assert main['DataEventsEnabled'] is True
    return main['wildcard_data_logging']


@pytest.mark.parametrize('selectors', [
    [basic()], [basic('arn:aws:lambda', LAMBDA)], [basic('arn:aws-us-gov:s3')], [basic(ReadWriteType=None)],
    [basic(ReadWriteType='ReadOnly'), basic(ReadWriteType='WriteOnly')],
    [advanced()], [advanced(LAMBDA)], [advanced(resources_ARN={'StartsWith': ['arn:aws:s3:::']})],
    [advanced(resources_ARN={'StartsWith': ['arn:aws:s3:::one/', 'arn:aws:s3:::']})],
    [reading('true'), reading('false')], [advanced(eventName={'Equals': ['DeleteObject']}), advanced()]],
    ids=['S3', 'Lambda', 'another partition', 'nothing said about reading', 'reading and writing apart',
         'advanced S3', 'advanced Lambda', 'every ARN', 'one ARN and every ARN',
         'advanced, reading and writing apart', 'a narrow and a wide one'])
def test_a_trail_that_records_everything(selectors):
    assert everything_is_recorded(*selectors) is True


@pytest.mark.parametrize('selectors', [
    [basic(ReadWriteType='ReadOnly')], [basic(ReadWriteType='WriteOnly')], [basic(ReadWriteType='New')],
    [basic(ReadWriteType='ReadOnly'), basic('arn:aws:lambda', LAMBDA, ReadWriteType='WriteOnly')],
    [basic(ReadWriteType='ReadOnly'), basic('arn:aws:s3:::one/', ReadWriteType='WriteOnly')],
    [reading('true')], [reading('false')], [reading('true'), reading('false', LAMBDA)],
    [advanced(eventName={'Equals': ['DeleteObject']})], [advanced(eventName={'NotEquals': ['GetObject']})],
    [advanced(userIdentity_arn={'NotStartsWith': ['arn:aws:sts::111111111111:assumed-role/app']})],
    [advanced(sessionCredentialFromConsole={'Equals': ['true']})], [advanced(aFieldOfTomorrow={'Equals': ['x']})],
    [advanced(resources_ARN={'StartsWith': ['arn:aws:s3:::one/']})],
    [advanced(resources_ARN={'StartsWith': ['arn:aws:s3:::'], 'NotStartsWith': ['arn:aws:s3:::one/']})],
    [advanced('AWS::DynamoDB::Table')]],
    ids=['reading', 'writing', 'an unknown answer', 'reading of S3, writing of Lambda', 'writing in one bucket',
         'advanced, reading', 'advanced, writing', 'advanced, reading of S3, writing of Lambda', 'one call',
         'all calls but one', 'all identities but one', 'console only', 'an unknown field', 'one bucket',
         'all buckets but one', 'another service'])
def test_a_trail_that_leaves_something_out(selectors):
    """The first ones counted as complete, so the rule about partial recording said nothing."""
    assert everything_is_recorded(*selectors) is False


STOPPED = {'GetTrailStatus': {**RECORDING, 'IsLogging': False}}
NO_DATA = basic(DataResources=[])


@pytest.mark.parametrize(('selector', 'status', 'reported', 'evidence'), [
    (basic(), {}, [], 'secure'),
    (basic('arn:aws:s3:::one/'), {}, ['partial-data-logging'], 'insecure'),
    (basic(ReadWriteType='WriteOnly'), {}, ['partial-data-logging'], 'insecure'),
    (NO_DATA, {}, ['no-data-logging'], 'not_applicable'),
    (basic(), STOPPED, ['no-logging'], 'not_applicable'),
    (basic('arn:aws:s3:::one/'), STOPPED, ['no-logging'], 'not_applicable'),
    (NO_DATA, STOPPED, ['no-data-logging', 'no-logging'], 'not_applicable')],
    ids=['everything', 'one bucket', 'writing only', 'no data events', 'stopped', 'stopped, one bucket',
         'stopped, no data events'])
def test_each_cause_has_one_finding(selector, status, reported, evidence):
    """X-101: the rule about partial recording reported a stopped trail and one without data events as well."""
    service, found, _, _ = collect_trails(trail('main'), GetEventSelectors={'EventSelectors': [selector]}, **status)
    names = ['no-data-logging', 'no-logging', 'partial-data-logging']
    rules = product_reader('aws')[1].read(
        {'rules': {f'cloudtrail-{name}.json': [{'enabled': True, 'level': 'warning'}] for name in names}}, 'the three rules')
    outcomes = evaluate(rules, inventory_of({'cloudtrail': service}))
    assert {name: outcomes[f'cloudtrail-{name}'].status.value for name in names} == {
        name: 'flagged' if name in reported else 'secure' for name in names}
    assert classify_cloudtrail_data_coverage(found['main']) == evidence
