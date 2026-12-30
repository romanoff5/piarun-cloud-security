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
    assert without_subscriptions(found['two']) == settings('two', details_collection_status='failed')
    assert gaps == [(status, 'sns', 'GetTopicAttributes' + code, REGION)] and account.messages == messages


def test_an_unread_page_of_subscriptions_keeps_those_before():
    pages = paged('Subscriptions', TOKEN, [subscription('news', 1)], [subscription('news', 2)])
    found, gaps, _ = collect_topics('news', ListSubscriptions=broken_later(pages, 'NextToken', denied()))
    assert found['news']['subscriptions_count'] == 1 and gaps == [('denied', 'sns', 'AccessDenied', REGION)]
    assert found['news']['subscriptions_inventory_status'] == 'failed'


def test_topics_stay_if_the_subscriptions_fail():
    found, gaps, _ = collect_topics('news', 'jobs', ListSubscriptions=error('InternalFailure'))
    assert {name: item['Owner'] for name, item in found.items()} == dict.fromkeys(('news', 'jobs'), ACCOUNT)
    assert set(gaps) == {('failed', 'sns', 'ResourceFetchFailed.subscriptions', REGION)}
    assert [(item['subscriptions'], item['subscriptions_count'], item['subscriptions_inventory_status'])
            for item in found.values()] == [({}, None, 'failed')] * 2


def without(entry, *names):
    return {name: value for name, value in entry.items() if name not in names}


@pytest.mark.parametrize('missing,protocol', [('Protocol', 'unknown'), ('SubscriptionArn', 'email')])
def test_a_subscription_without_a_field_is_shown_with_the_others(missing, protocol):
    """X-70. The missing field is unknown, and there is a gap."""
    listed = [without(subscription('news', 1), missing), subscription('news', 2), subscription('jobs', 3)]
    found, gaps, account = collect_topics('news', 'jobs', ListSubscriptions={'Subscriptions': listed})
    assert {name: item['subscriptions_count'] for name, item in found.items()} == {'news': 2, 'jobs': 1}
    assert found['news']['subscriptions']['protocol'][protocol][0]['Endpoint'] == 'to-1'
    assert gaps == [('partial', 'sns', 'SubscriptionFieldMissing', REGION)] and account.messages == 1


def test_a_subscription_of_an_unknown_topic_can_belong_to_any():
    listed = [without(subscription('news', 1), 'TopicArn'), subscription('news', 2)]
    found, gaps, account = collect_topics('news', 'jobs', ListSubscriptions={'Subscriptions': listed})
    assert {name: (item['subscriptions_count'], item['subscriptions_inventory_status']) for name, item in found.items()} == {
        'news': (1, 'failed'), 'jobs': (None, 'failed')}
    assert gaps == [('partial', 'sns', 'SubscriptionWithoutTopic', REGION)] and account.requests['sns:ListSubscriptions'] == 1


@pytest.mark.parametrize('name', ['Policy', 'DeliveryPolicy', 'EffectiveDeliveryPolicy'])
def test_an_unreadable_document_costs_only_itself(name):
    def answer(request):
        found = attributes(request)
        found['Attributes'].update({'Policy': json.dumps({'Statement': STATEMENT}), 'KmsMasterKeyId': 'alias/k'})
        if request['TopicArn'] == arn('two'):
            found['Attributes'][name] = 'no json'
        return found
    found, gaps, account = collect_topics('one', 'two', 'three', GetTopicAttributes=answer)
    assert list(found) == ['one', 'two', 'three'] and found['two']['KmsMasterKeyId'] == 'alias/k'
    assert found['two'][name] is None and found['two']['unreadable_documents'] == [name]
    assert 'unreadable_documents' not in found['one'] and found['three']['Policy'] == {'Statement': [STATEMENT]}
    assert gaps == [('failed', 'sns', f'Topic{name}Unreadable', REGION)] and account.messages == 1


def test_a_topic_without_an_arn_costs_only_itself():
    found, gaps, _ = collect_topics(ListTopics={'Topics': [topic('one'), {}, topic('two')]})
    assert list(found) == ['one', 'two'] and ('failed', 'sns', 'ResourceFetchFailed.topics', REGION) in gaps
