"""SNS topics and their subscriptions as their collector delivers them, from answers that a test describes by hand."""
import json

import pytest

from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

STATEMENT = {'Effect': 'Allow', 'Principal': '*', 'Action': 'SNS:Publish', 'Resource': '*'}
RETRIES = {'http': {'defaultHealthyRetryPolicy': {'numRetries': 3}}}
TOKEN = ('NextToken', 'NextToken')


def arn(name):
    return f'arn:aws:sns:{REGION}:{ACCOUNT}:{name}'


def topic(name):
    return {'TopicArn': arn(name)}


def subscription(name, number, protocol='email', **more):
    return {'SubscriptionArn': arn(f'{name}:{number}'), 'Protocol': protocol, 'Endpoint': f'to-{number}', 'Owner': ACCOUNT,
            'TopicArn': arn(name), **more}


def attributes(request):
    return {'Attributes': {'TopicArn': request['TopicArn'], 'Owner': ACCOUNT, 'DisplayName': 'Shown'}}


def collect_topics(*names, **answers):
    """({name of the topic: topic}, gaps, account)"""
    every = {'ListTopics': {'Topics': [topic(name) for name in names]}, 'GetTopicAttributes': attributes,
             'ListSubscriptions': {'Subscriptions': []}, **answers}
    service, gaps, account = collect('sns', {'sns:' + name: answer for name, answer in every.items()})
    found = service['regions'][REGION]['topics']
    assert all(key == get_non_provider_id(item['name']) for key, item in found.items())
    return {item['name']: item for item in found.values()}, gaps, account


def settings(name, **known):
    """A topic without its subscriptions."""
    return {'name': name, 'arn': arn(name), **dict.fromkeys(
        ('Owner', 'DisplayName', 'Policy', 'DeliveryPolicy', 'EffectiveDeliveryPolicy')), **known}


def without_subscriptions(found):
    return {name: value for name, value in found.items() if not name.startswith('subscriptions')}


def test_settings_of_a_topic():
    """A policy with one statement gets a list, and texts with JSON are read."""
    everything = {'Attributes': {
        'TopicArn': arn('news'), 'Owner': ACCOUNT, 'DisplayName': 'Shown', 'KmsMasterKeyId': 'alias/k', 'SubscriptionsPending': '1',
        'Policy': json.dumps({'Statement': STATEMENT}), 'DeliveryPolicy': json.dumps(RETRIES),
        'EffectiveDeliveryPolicy': json.dumps(RETRIES)}}
    found, gaps, account = collect_topics('news', GetTopicAttributes=everything)
    assert without_subscriptions(found['news']) == settings(
        'news', Owner=ACCOUNT, DisplayName='Shown', KmsMasterKeyId='alias/k', Policy={'Statement': [STATEMENT]},
        DeliveryPolicy=RETRIES, EffectiveDeliveryPolicy=RETRIES)
    assert gaps == [] and account.messages == 0


def test_a_missing_setting_is_unknown():
    found, gaps, _ = collect_topics('news', GetTopicAttributes={'Attributes': {}})
    assert found['news'] == {**settings('news'), 'subscriptions': {'protocol': {}}, 'subscriptions_count': 0} and gaps == []


def test_subscriptions_belong_to_their_topic_and_are_sorted_by_protocol():
    entries = [subscription('news', 1), subscription('jobs', 2), subscription('news', 3, 'https'), subscription('news', 4)]
    found, gaps, account = collect_topics('news', 'jobs', 'empty', ListSubscriptions=paged(
        'Subscriptions', TOKEN, entries[:2], entries[2:]))

    def shown(name, number):
        return {'arn': arn(f'{name}:{number}'), 'Endpoint': f'to-{number}', 'Owner': ACCOUNT, 'topic_name': name}
    assert {name: (item['subscriptions'], item['subscriptions_count']) for name, item in found.items()} == {
        'news': ({'protocol': {'email': [shown('news', 1), shown('news', 4)], 'https': [shown('news', 3)]}}, 3),
        'jobs': ({'protocol': {'email': [shown('jobs', 2)]}}, 1), 'empty': ({'protocol': {}}, 0)}
    assert gaps == [] and account.requests['sns:ListSubscriptions'] == 2  # Once for the Region, with two pages.


def test_every_page_of_topics_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('Topics', TOKEN, [topic('one')], [topic('two')])
    found, gaps, _ = collect_topics(ListTopics=pages)
    assert list(found) == ['one', 'two'] and gaps == []
    for problem, gap in ((denied(), ('denied', 'sns', 'AccessDenied', REGION)),
                         (error('Throttling'), ('failed', 'sns', 'ListTopicsThrottling', REGION))):
        found, gaps, _ = collect_topics(ListTopics=broken_later(pages, 'NextToken', problem))
        assert list(found) == ['one'] and gaps == [gap]
    found, gaps, account = collect_topics(ListTopics=error('InternalFailure'))
    assert found == {} and gaps == [('failed', 'sns', 'ListTopicsInternalFailure', REGION)] and account.messages == 1


@pytest.mark.parametrize('problem, status, code, messages', [
    (denied(), 'denied', 'AccessDenied', 1), (error('Throttling'), 'failed', 'Throttling', 1),
    (error('NotFound', 404), 'failed', 'NotFound', 0)])
def test_refused_settings_cost_only_themselves(problem, status, code, messages):
    """A topic that was deleted meanwhile is only a warning."""
    def answer(request):
        if request['TopicArn'] == arn('two'):
            raise problem
        return attributes(request)
    found, gaps, account = collect_topics('one', 'two', 'three', GetTopicAttributes=answer)
    assert {name: item['Owner'] for name, item in found.items()} == {'one': ACCOUNT, 'two': None, 'three': ACCOUNT}
    assert without_subscriptions(found['two']) == settings('two')
    assert gaps == [(status, 'sns', 'GetTopicAttributes' + code, REGION)] and account.messages == messages


def test_an_unread_page_of_subscriptions_keeps_those_before():
    pages = paged('Subscriptions', TOKEN, [subscription('news', 1)], [subscription('news', 2)])
    found, gaps, _ = collect_topics('news', ListSubscriptions=broken_later(pages, 'NextToken', denied()))
    assert found['news']['subscriptions_count'] == 1 and gaps == [('denied', 'sns', 'AccessDenied', REGION)]


def test_topics_stay_if_the_subscriptions_fail():
    found, gaps, _ = collect_topics('news', 'jobs', ListSubscriptions=error('InternalFailure'))
    assert {name: item['Owner'] for name, item in found.items()} == dict.fromkeys(('news', 'jobs'), ACCOUNT)
    assert set(gaps) == {('failed', 'sns', 'ResourceFetchFailed.subscriptions', REGION)}
    assert [item['subscriptions'] for item in found.values()] == [{}, {}]


def test_the_subscriptions_before_a_broken_one_stay():
    good, broken = subscription('news', 1), {'TopicArn': arn('news'), 'SubscriptionArn': arn('news:2')}
    found, gaps, _ = collect_topics('news', ListSubscriptions={'Subscriptions': [good, broken]})
    assert [item['Endpoint'] for item in found['news']['subscriptions']['protocol']['email']] == ['to-1']
    assert found['news']['subscriptions_count'] == 1
    assert ('failed', 'sns', 'ResourceFetchFailed.subscriptions', REGION) in gaps


def test_a_subscription_without_a_necessary_field_is_a_gap():
    for field in ('Protocol', 'SubscriptionArn', 'TopicArn'):
        broken = {name: value for name, value in subscription('news', 1).items() if name != field}
        found, gaps, account = collect_topics('news', 'jobs', ListSubscriptions={'Subscriptions': [broken]})
        assert list(found) == ['news', 'jobs'] and ('failed', 'sns', 'ResourceFetchFailed.subscriptions', REGION) in gaps, field
        assert account.requests['sns:ListSubscriptions'] == 1
