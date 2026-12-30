"""Run AWS collectors offline against the real SDK client, its paginators and its service model."""
from types import SimpleNamespace
from unittest.mock import patch

import boto3
from botocore.exceptions import ClientError, ParamValidationError
from botocore.validate import validate_parameters

from ScoutSuite.core.run_context import RunContext
from ScoutSuite.bridge.aws_base import AWSFacadeUtils
from ScoutSuite.bridge.aws_secrets import SECRET_DETECTOR
from tests.fixtures import ROOT
from tests.test_p6b_danger_rules import ACCOUNT, REGION, evaluate, regional


def denied(code='AccessDeniedException'):
    return ClientError({'Error': {'Code': code, 'Message': 'synthetic'}}, 'Operation')


def collect(service, facade, resources, answers):
    """Return ({service: Region data}, collection issues).

    resources maps a report key to its collector class. answers maps an SDK operation to a response, an
    exception, or a function of the request parameters. Nothing is sent: requests and responses are checked
    against the SDK model.
    """
    mistakes = []  # The collectors turn an exception into a gap, which would hide an invalid request or sample.

    def valid(value, shape):
        try:
            validate_parameters(value, shape)
        except ParamValidationError as e:
            mistakes.append(str(e))

    def call(client, operation, parameters):
        model = client.meta.service_model.operation_model(operation)
        valid(parameters, model.input_shape)
        if operation not in answers:
            mistakes.append('No answer for ' + operation)
        answer = answers[operation]
        answer = answer(parameters) if callable(answer) else answer
        if isinstance(answer, Exception):
            raise answer
        valid(answer, model.output_shape)
        return answer

    def client(name, *_):
        result = boto3.client(name, region_name=REGION, aws_access_key_id='synthetic', aws_secret_access_key='synthetic')
        result._make_api_call = lambda operation, parameters: call(result, operation, parameters)
        return result

    provider = SimpleNamespace(
        partition='aws', owner_id=ACCOUNT, secret_detector=SECRET_DETECTOR, **{service: facade(None)})
    context, found = RunContext('aws').setup(), {}
    try:
        with patch.object(AWSFacadeUtils, 'get_client', side_effect=client):
            for key, resource in resources.items():
                collected = resource(provider, REGION)
                context.loop.run_until_complete(collected.fetch_all())
                found[key] = dict(collected)
        assert not mistakes, mistakes
        return {service: regional(**found)}, list(context.collection_issues)
    finally:
        context.cleanup()


def gaps(issues):
    return {(row['scope'], row['status'], row['region']) for row in issues}


def only(services, *path):
    """The single resource below service, collection[, child collection ...]."""
    service, *keys = path
    item = services[service]['regions'][REGION]
    for key in keys:
        item, = item[key].values()
    return item


def check_rule(rule, case, empty, tmp_path):
    """Vulnerable, secure, empty and failed inventories."""
    vulnerable, secure, expected = case
    finding, = evaluate(rule, vulnerable, tmp_path).values()
    assert finding['flagged_items'] == expected and len(finding['items']) == expected
    for services in secure:
        assert [row['items'] for row in evaluate(rule, services, tmp_path).values()] == [[]]
    finding, = evaluate(rule, empty, tmp_path).values()
    assert finding['flagged_items'] == 0 and finding['assessment_status'] != 'incomplete'
    finding, = evaluate(rule, empty, tmp_path, collection_issue=True).values()
    assert finding['flagged_items'] == 0 and finding['assessment_status'] == 'incomplete'


def check_unknown(rule, services, tmp_path):
    """The resource is there but could not be read."""
    finding, = evaluate(rule, services, tmp_path).values()
    counts = finding['evaluation_summary']['counts']
    assert (counts['unknown'], counts['secure'], finding['flagged_items']) == (1, 0, 0), rule


def check_partial(service, resource, singular):
    text = (ROOT / f'ScoutSuite/output/data/html/partials/aws/services.{service}.regions.id.{resource}.html').read_text(
        encoding='utf-8')
    assert '{{{' not in text and 'href' not in text and f'single_{service}_{singular}_template' in text
