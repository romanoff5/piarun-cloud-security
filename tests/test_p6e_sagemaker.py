"""SageMaker: collection, normalisation without secret values, and rules on collected resources."""
from functools import partial
import json

import pytest

from piarun.providers.aws.facade.sagemaker import SageMakerFacade
from piarun.providers.aws.resources.sagemaker.domains import Domains
from piarun.providers.aws.resources.sagemaker.models import Models
from piarun.providers.aws.resources.sagemaker.notebooks import Notebooks
from ScoutSuite.bridge.aws_secrets import SECRET_DETECTOR
from tests.aws_collect import REGION, check_partial, check_rule, check_unknown, collect, denied, gaps, only, regional

ARN = f'arn:aws:sagemaker:{REGION}:111111111111:'
SECRET = 'Sup3rSecretValue!'


def scan(notebook=None, domain=None, model=None, **answers):
    """One notebook instance, one domain and one model, unless answers say otherwise."""
    return collect('sagemaker', partial(SageMakerFacade, secret_detector=SECRET_DETECTOR), {'notebooks': Notebooks, 'domains': Domains, 'models': Models}, {
        'ListNotebookInstances': {'NotebookInstances': [] if notebook is None else [{
            'NotebookInstanceName': 'demo', 'NotebookInstanceArn': ARN + 'notebook-instance/demo',
            'DefaultCodeRepository': f'https://user:{SECRET}@git.example.com/repo'}]},
        'DescribeNotebookInstance': {
            'DirectInternetAccess': 'Disabled', 'RootAccess': 'Disabled', 'RoleArn': 'arn:aws:iam::111111111111:role/demo',
            'InstanceMetadataServiceConfiguration': {'MinimumInstanceMetadataServiceVersion': '2'}, **(notebook or {})},
        'ListDomains': {'Domains': [] if domain is None else [
            {'DomainId': 'd-1', 'DomainName': 'studio', 'DomainArn': ARN + 'domain/d-1'}]},
        'DescribeDomain': {'AppNetworkAccessType': 'VpcOnly', **(domain or {})},
        'ListModels': {'Models': [] if model is None else [
            {'ModelName': 'demo', 'ModelArn': ARN + 'model/demo', 'CreationTime': 0}]},
        'DescribeModel': {'ModelName': 'demo', 'ModelArn': ARN + 'model/demo', 'CreationTime': 0, **(model or {})},
        **answers})


def container(**environment):
    return {'EnableNetworkIsolation': True, 'PrimaryContainer': {'Image': 'image', 'Environment': environment}}


NETWORK = {'VpcConfig': {'SecurityGroupIds': ['sg-1'], 'Subnets': ['subnet-1']}}
IMDS_V1 = {'InstanceMetadataServiceConfiguration': {'MinimumInstanceMetadataServiceVersion': '1'}}
CASES = {
    'sagemaker-notebook-direct-internet-access': (scan({'DirectInternetAccess': 'Enabled'})[0], [scan({})[0]], 1),
    'sagemaker-notebook-root-access': (scan({'RootAccess': 'Enabled'})[0], [scan({})[0]], 1),
    'sagemaker-notebook-imds-v1': (scan(IMDS_V1)[0], [scan({})[0]], 1),
    'sagemaker-domain-direct-internet-access': (
        scan(domain={'AppNetworkAccessType': 'PublicInternetOnly'})[0], [scan(domain={})[0]], 1),
    'sagemaker-model-environment-secrets': (
        scan(model=container(DB_PASSWORD=SECRET))[0],
        [scan(model=container(MODE='fast', DB_PASSWORD='arn:aws:secretsmanager:eu-west-1:111111111111:secret:db'))[0]], 1),
    'sagemaker-model-without-network-control': (
        scan(model={})[0], [scan(model=NETWORK)[0], scan(model=container())[0]], 1),
}


@pytest.mark.parametrize('rule', sorted(CASES))
def test_rules(rule, tmp_path):
    check_rule(rule, CASES[rule], {'sagemaker': regional(notebooks={}, domains={}, models={})}, tmp_path)


@pytest.mark.parametrize('kind,operation', [
    ('notebook', 'DescribeNotebookInstance'), ('domain', 'DescribeDomain'), ('model', 'DescribeModel')])
def test_a_resource_that_was_not_described_is_unknown(kind, operation, tmp_path):
    services, issues = scan(**{kind: {}, operation: denied()})
    assert gaps(issues) == {('sagemaker', 'denied', REGION)}
    for rule in CASES:
        if rule.startswith('sagemaker-' + kind):
            check_unknown(rule, services, tmp_path)


@pytest.mark.parametrize('operation', ['ListNotebookInstances', 'ListDomains', 'ListModels'])
def test_a_denied_list_is_a_gap_and_the_other_lists_are_kept(operation):
    services, issues = scan({}, {}, {}, **{operation: denied()})
    found = services['sagemaker']['regions'][REGION]
    assert gaps(issues) == {('sagemaker', 'denied', REGION)}
    assert sorted(len(found[kind]) for kind in ('notebooks', 'domains', 'models')) == [0, 1, 1]


def test_secret_values_are_not_kept():
    services, issues = scan({}, {}, container(DB_PASSWORD=SECRET, MODE='fast'))
    assert not issues and SECRET not in json.dumps(services) and 'fast' not in json.dumps(services)
    found, = only(services, 'sagemaker', 'models')['containers']
    assert found['variable_names'] == ['DB_PASSWORD', 'MODE'] and found['image'] == 'image'
    assert [row['location'] for row in found['secret_detections']] == ['environment: DB_PASSWORD']
    assert only(services, 'sagemaker', 'notebooks')['code_repositories'] == ['https://git.example.com/repo']


def test_every_container_of_a_pipeline_is_checked():
    services, _ = scan(model={'Containers': [{'Image': 'one'}, {'Image': 'two', 'Environment': {'API_TOKEN': SECRET}}]})
    item = only(services, 'sagemaker', 'models')
    assert [row['image'] for row in item['containers']] == ['one', 'two'] and item['environment_secret_status'] == 'detected'


def test_partials():
    for resource in ('notebook', 'domain', 'model'):
        check_partial('sagemaker', resource + 's', resource)
