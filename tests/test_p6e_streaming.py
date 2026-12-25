"""Kinesis and MSK: collection, normalisation, and rules on collected streams and clusters."""
import json

import pytest

from ScoutSuite.providers.aws.facade.kinesis import KinesisFacade
from ScoutSuite.providers.aws.facade.msk import MSKFacade
from ScoutSuite.providers.aws.resources.kinesis.streams import Streams
from ScoutSuite.providers.aws.resources.msk.clusters import Clusters
from tests.aws_collect import (
    ACCOUNT, REGION, check_partial, check_rule, check_unknown, collect, denied, evaluate, gaps, only,
    regional)

STREAM = f'arn:aws:kinesis:{REGION}:{ACCOUNT}:stream/'
EVERYONE, NAMED, OWN = '*', {'AWS': '222222222222'}, {'AWS': ACCOUNT}
ON = {'Enabled': True}


def document(principal):
    return {'Policy': json.dumps({'Statement': [{'Effect': 'Allow', 'Principal': principal, 'Action': '*', 'Resource': '*'}]})}


def stream(encryption='NONE', principal=None, names=('orders.v1',), **answers):
    def details(parameters):
        return {'StreamDescriptionSummary': {
            'StreamName': parameters['StreamName'], 'StreamARN': STREAM + parameters['StreamName'], 'StreamStatus': 'ACTIVE',
            'RetentionPeriodHours': 24, 'StreamCreationTimestamp': 0, 'EnhancedMonitoring': [], 'OpenShardCount': 1,
            'EncryptionType': encryption}}
    return collect('kinesis', KinesisFacade, {'streams': Streams}, {
        'ListStreams': {'StreamNames': list(names), 'HasMoreStreams': False}, 'DescribeStreamSummary': details,
        'GetResourcePolicy': document(principal) if principal else {'Policy': '{}'}, **answers})


def cluster(principal=None, public='DISABLED', clients='TLS', brokers=True, authentication=None, logs=None, **answers):
    provisioned = {
        'BrokerNodeGroupInfo': {'ClientSubnets': ['subnet-1'], 'InstanceType': 'kafka.m5.large',
                                'ConnectivityInfo': {'PublicAccess': {'Type': public}}},
        'ClientAuthentication': authentication or {'Sasl': {'Iam': ON}, 'Unauthenticated': {'Enabled': False}},
        'EncryptionInfo': {'EncryptionInTransit': {'ClientBroker': clients, 'InCluster': brokers}},
        'LoggingInfo': {'BrokerLogs': logs or {'S3': {**ON, 'Bucket': 'logs'}, 'Firehose': {'Enabled': False}}},
        'NumberOfBrokerNodes': 3}
    row = {'ClusterName': 'demo', 'ClusterArn': 'arn:cluster', 'ClusterType': 'PROVISIONED', 'Provisioned': provisioned}
    return collect('msk', MSKFacade, {'clusters': Clusters}, {
        'ListClustersV2': {'ClusterInfoList': [row]},
        'GetClusterPolicy': document(principal) if principal else denied('NotFoundException'), **answers})


SERVERLESS = {'ListClustersV2': {'ClusterInfoList': [{
    'ClusterName': 'demo', 'ClusterArn': 'arn:cluster', 'ClusterType': 'SERVERLESS',
    'Serverless': {'VpcConfigs': [{'SubnetIds': ['subnet-1']}], 'ClientAuthentication': {'Sasl': {'Iam': ON}}}}]}}
SCRAM = {'Sasl': {'Scram': ON}}
CASES = {
    'kinesis-stream-not-encrypted': (stream()[0], [stream('KMS')[0]], 1),
    'kinesis-stream-open-to-everyone': (stream(principal=EVERYONE)[0], [stream()[0], stream(principal=NAMED)[0]], 1),
    'kinesis-stream-cross-account-access': (stream(principal=NAMED)[0], [stream()[0], stream(principal=OWN)[0]], 1),
    'msk-cluster-publicly-accessible': (cluster(public='SERVICE_PROVIDED_EIPS')[0], [cluster()[0]], 1),
    'msk-cluster-unauthenticated-access': (
        cluster(authentication={**SCRAM, 'Unauthenticated': ON})[0], [cluster()[0], cluster(authentication=SCRAM)[0]], 1),
    'msk-cluster-plaintext-clients': (cluster(clients='TLS_PLAINTEXT')[0], [cluster()[0]], 1),
    'msk-cluster-plaintext-between-brokers': (cluster(brokers=False)[0], [cluster()[0]], 1),
    'msk-cluster-without-broker-logs': (cluster(logs={'S3': {'Enabled': False}})[0], [cluster()[0]], 1),
    'msk-cluster-cross-account-access': (cluster(NAMED)[0], [cluster()[0], cluster(OWN)[0]], 1),
    'msk-cluster-policy-open-to-everyone': (cluster(EVERYONE)[0], [cluster()[0], cluster(NAMED)[0]], 1),
}
EMPTY = {'kinesis': regional(streams={}), 'msk': regional(clusters={})}


@pytest.mark.parametrize('rule', sorted(CASES))
def test_rules(rule, tmp_path):
    service = rule.split('-')[0]
    check_rule(rule, CASES[rule], {service: EMPTY[service]}, tmp_path)


@pytest.mark.parametrize('collected,service,rules', [
    (stream(DescribeStreamSummary=denied()), 'kinesis', [rule for rule in CASES if rule.startswith('kinesis')]),
    (stream(GetResourcePolicy=denied()), 'kinesis', ['kinesis-stream-open-to-everyone']),
    (cluster(GetClusterPolicy=denied()), 'msk', ['msk-cluster-policy-open-to-everyone', 'msk-cluster-cross-account-access'])])
def test_a_denied_read_is_a_gap_and_the_resource_unknown(collected, service, rules, tmp_path):
    services, issues = collected
    assert gaps(issues) == {(service, 'denied', REGION)}
    for rule in rules:
        check_unknown(rule, services, tmp_path)


def test_a_denied_list_is_a_gap():
    assert gaps(stream(ListStreams=denied())[1]) == {('kinesis', 'denied', REGION)}
    assert gaps(cluster(ListClustersV2=denied())[1]) == {('msk', 'denied', REGION)}


def test_every_stream_page_is_read():
    def page(parameters):
        first = not parameters.get('NextToken')
        return {'StreamNames': ['a'] if first else ['b'], 'HasMoreStreams': first, **({'NextToken': 'next'} if first else {})}
    services, issues = stream(ListStreams=page)
    found = services['kinesis']['regions'][REGION]['streams'].values()
    assert sorted(row['arn'] for row in found) == [STREAM + 'a', STREAM + 'b'] and not issues


def test_a_cluster_without_any_authentication_setting_is_open():
    raw = {'ClusterName': 'demo', 'ClusterArn': 'arn:cluster', 'ClusterType': 'PROVISIONED',
           'Provisioned': {'BrokerNodeGroupInfo': {'ClientSubnets': [], 'InstanceType': 'kafka.m5.large'}, 'NumberOfBrokerNodes': 1}}
    item = only(cluster(ListClustersV2={'ClusterInfoList': [raw]})[0], 'msk', 'clusters')
    assert (item['unauthenticated_access'], item['public_access'], item['client_plaintext']) == ('allowed', 'unknown', 'unknown')


def test_provisioned_rules_do_not_apply_to_a_serverless_cluster(tmp_path):
    services, issues = cluster(**SERVERLESS)
    item = only(services, 'msk', 'clusters')
    assert not issues and item['authentication_methods'] == ['iam'] and item['subnet_ids'] == ['subnet-1']
    for rule in CASES:
        if rule.startswith('msk'):
            finding, = evaluate(rule, services, tmp_path).values()
            assert finding['flagged_items'] == 0 and finding['evaluation_summary']['counts']['unknown'] == 0, rule


def test_partials():
    check_partial('kinesis', 'streams', 'stream')
    check_partial('msk', 'clusters', 'cluster')
