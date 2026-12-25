"""A synthetic AWS account: answers to API requests, checked against the service models of the AWS SDK.

It knows AWS and nothing about the scanner. An operation answers with a mapping, an exception, or a function of the
request parameters. A listing without an answer is empty, as in a new account.
"""
import collections
import datetime

from botocore.exceptions import ClientError, ParamValidationError
from botocore.validate import validate_parameters


ACCOUNT, OTHER_ACCOUNT = '111111111111', '222222222222'
REGION = 'eu-west-1'
NOW = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def days_ago(days):
    return NOW - datetime.timedelta(days=days)


def error(code, status=400):
    return ClientError({'Error': {'Code': code, 'Message': 'synthetic'}, 'ResponseMetadata': {'HTTPStatusCode': status}},
                       'Operation')


def denied():
    return error('AccessDenied', 403)


def empty_answer(shape):
    """The answer of an account without resources: empty lists, and zero, false or a plain word where a value is required."""
    def value(member, required):
        if member.type_name == 'list':
            return []
        if member.type_name == 'map':
            return {}
        if member.type_name == 'structure':
            return empty_answer(member) if required else None
        plain = {'string': 'none', 'boolean': False, 'timestamp': NOW, 'blob': b''}
        return plain.get(member.type_name, 0) if required else None

    members = {name: value(member, name in shape.required_members) for name, member in shape.members.items()}
    return {name: item for name, item in members.items() if item is not None}


class SyntheticAccount:
    def __init__(self, answers=None):
        self.answers = {'sts:GetCallerIdentity': {
            'Arn': f'arn:aws:iam::{ACCOUNT}:user/audit', 'Account': ACCOUNT, 'UserId': 'AIDASYNTHETIC'}, **(answers or {})}
        self.mistakes = []  # A scanner may turn an exception into a gap, which would hide a wrong request or sample.
        self.requests = collections.Counter()

    def _check(self, value, shape, what):
        try:
            if shape is not None:
                validate_parameters(value, shape)
        except ParamValidationError as problem:
            self.mistakes.append(f'{what}: {problem}')

    def answer(self, model, operation, parameters):
        """What AWS would return for one request. The model is the SDK's service model."""
        name = f'{model.service_name}:{operation}'
        self.requests[name] += 1
        shapes = model.operation_model(operation)
        self._check(parameters, shapes.input_shape, 'Request ' + name)
        result = self.answers.get(name)
        if callable(result):
            result = result(parameters)
        if isinstance(result, Exception):
            raise result
        if result is None:
            if not operation.startswith(('List', 'Describe', 'Get', 'Lookup')):
                self.mistakes.append('No answer for ' + name)
            result = empty_answer(shapes.output_shape) if shapes.output_shape else {}
        self._check(result, shapes.output_shape, 'Answer ' + name)
        return result
