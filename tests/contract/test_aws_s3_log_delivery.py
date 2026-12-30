"""Access logs that CloudWatch Logs delivers, from the answers of AWS to the bucket and to the finding (X-97)."""
import pytest

from piarun.model import Outcome
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied
from tests.contract.declared import evaluate, inventory_of, product_reader
from tests.contract.test_aws_s3 import collect_s3

SOURCES, DELIVERIES = 'logs:DescribeDeliverySources', 'logs:DescribeDeliveries'
RULE = 's3-bucket-no-logging'


def destination(name):
    return f'arn:aws:logs:{REGION}:{ACCOUNT}:delivery-destination:{name}'


def source(bucket, **changed):
    return {'name': 'from-' + bucket, 'resourceArns': ['arn:aws:s3:::' + bucket], 'service': 's3',
            'logType': 'S3_SERVER_ACCESS_LOGS', **changed}


def delivery(bucket, target='group'):
    return {'id': 'd', 'deliverySourceName': 'from-' + bucket, 'deliveryDestinationArn': destination(target)}


def collected(sources, deliveries, *names, **more):
    """({bucket: (status, destinations)}, the service, account)"""
    service, gaps, account = collect_s3(*(names or ('data',)), **{SOURCES: sources, DELIVERIES: deliveries}, **more)
    assert gaps == []
    found = {bucket['name']: (bucket['log_delivery_status'], bucket['log_delivery_destinations'])
             for bucket in service['buckets'].values()}
    return found, service, account


def judged(service):
    files, reader = product_reader('aws')
    entries = files.read('rulesets/default.json')['rules'][RULE + '.json']
    finding = evaluate(reader.read({'rules': {RULE + '.json': entries}}, 'x-97'), inventory_of({'s3': dict(service)}))[RULE]
    return [item.outcome for item in finding.items]


def test_each_bucket_has_its_own_deliveries():
    found, service, account = collected(
        {'deliverySources': [source('data'), source('quiet')]},
        {'deliveries': [delivery('data', 'two'), delivery('data', 'one')]}, 'data', 'quiet', 'other')
    assert found == {'data': ('configured', [destination('one'), destination('two')]), 'quiet': ('none', []), 'other': ('none', [])}
    assert (account.requests[SOURCES], account.requests[DELIVERIES], account.messages) == (1, 1, 0)
    assert sorted(outcome.value for outcome in judged(service)) == ['insecure', 'insecure', 'secure']


@pytest.mark.parametrize('changed', [{'logType': 'OTHER_LOGS'}, {'status': 'INACTIVE'}, {'resourceArns': ['arn:aws:s3:::data2']}],
                         ids=str)
def test_a_source_that_sends_no_access_logs_of_the_bucket(changed):
    found, service, _ = collected({'deliverySources': [source('data', **changed)]}, {'deliveries': [delivery('data')]})
    assert found == {'data': ('none', [])} and judged(service) == [Outcome.INSECURE]


def test_every_page_is_read():
    def pages(request):
        return {'deliverySources': [source('data')]} if request.get('nextToken') else {
            'deliverySources': [source('other')], 'nextToken': 'more'}
    assert collected(pages, {'deliveries': [delivery('data')]})[0] == {'data': ('configured', [destination('group')])}


@pytest.mark.parametrize('refused', [(denied(), {'deliveries': []}), ({'deliverySources': [source('data')]}, denied())],
                         ids=['sources', 'deliveries'])
def test_a_refused_question_is_unknown_and_hides_no_finding(refused):
    found, service, account = collected(*refused)
    assert found == {'data': ('unknown', [])} and account.messages == 1
    assert judged(service) == [Outcome.INSECURE]


def test_logs_in_a_bucket_need_no_delivery():
    _, service, _ = collected({'deliverySources': []}, {'deliveries': []},
                              GetBucketLogging={'LoggingEnabled': {'TargetBucket': 'logs', 'TargetPrefix': ''}})
    assert judged(service) == [Outcome.SECURE]


def test_each_region_is_asked_once_and_a_bucket_without_a_region_is_unknown():
    found, _, account = collected({'deliverySources': []}, {'deliveries': []}, 'one', 'two', GetBucketLocation=lambda request: {
        'LocationConstraint': {'one': REGION, 'two': 'eu-central-1'}[request['Bucket']]})
    assert found == {'one': ('none', []), 'two': ('none', [])} and account.requests[SOURCES] == 2
    assert account.requests[DELIVERIES] == 0  # Nothing to ask for without a source.
    service, _, _ = collect_s3('data', GetBucketLocation=denied())
    assert [bucket['log_delivery_status'] for bucket in service['buckets'].values()] == ['unknown']
