"""A synthetic AWS account: answers to API requests, checked against the service models of the AWS SDK.

It knows AWS and nothing about the scanner. An operation answers with a mapping, an exception, or a function of the
request parameters. Without an answer, a setting has its default and a listing is empty, as in a new account.
"""
import collections
import copy
import datetime
import threading

from botocore.exceptions import ClientError, ParamValidationError
from botocore.validate import validate_parameters

from tests.contract.aws_defaults import DEFAULTS


ACCOUNT, OTHER_ACCOUNT = '111111111111', '222222222222'
REGION = 'eu-west-1'
NOW = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def days_ago(days):
    return NOW - datetime.timedelta(days=days)


LAST_PAGE = ('Truncated', 'IsTruncated')


def empty_answer(shape):
    """The answer of an account without resources: empty lists, and a zero, false or plain word where required."""
    def value(member, required):
        if member.type_name == 'list':
            return []
        if member.type_name == 'map':
            return {}
        if member.type_name == 'structure':
            return empty_answer(member) if required else None
        plain = {'string': 'none', 'boolean': False, 'timestamp': NOW, 'blob': b''}
        return plain.get(member.type_name, 0) if required else None

    needed = {*shape.required_members, *LAST_PAGE}
    members = {name: value(member, name in needed) for name, member in shape.members.items()}
    return {name: item for name, item in members.items() if item is not None}


class SyntheticAccount:
    def __init__(self, answers=None):
        self.answers = {**DEFAULTS, 'sts:GetCallerIdentity': {
            'Arn': f'arn:aws:iam::{ACCOUNT}:user/audit', 'Account': ACCOUNT, 'UserId': 'AIDASYNTHETIC'}, **(answers or {})}
        self.mistakes = []  # A scanner may turn an exception into a gap, which would hide a wrong request or sample.
        self.requests, self._lock = collections.Counter(), threading.Lock()

    def _requested(self, name):
        with self._lock:  # Collectors ask from several threads, and += alone can lose a request.
            self.requests[name] += 1

    def _check(self, value, shape, what):
        try:
            if shape is not None:
                validate_parameters(value, shape)
        except ParamValidationError as problem:
            self.mistakes.append(f'{what}: {problem}')

    def _prepared(self, name, parameters):
        """The answer that the test describes, or None. A mistake in the description must not look like an AWS error."""
        result = self.answers.get(name)
        try:
            result = result(parameters) if callable(result) else result
        except ClientError:
            raise
        except Exception as problem:
            self.mistakes.append(f'Answer {name}: {problem!r}')
            raise
        if isinstance(result, Exception):
            raise result
        return result

    def answer(self, model, operation, parameters):
        """What AWS would return for one request. The model is the SDK's service model."""
        name = f'{model.service_name}:{operation}'
        self._requested(name)
        shapes = model.operation_model(operation)
        self._check(parameters, shapes.input_shape, 'Request ' + name)
        result = self._prepared(name, parameters)
        if result is None:
            if not operation.startswith(('List', 'Describe', 'Get', 'Lookup')):
                self.mistakes.append('No answer for ' + name)
            result = empty_answer(shapes.output_shape) if shapes.output_shape else {}
        self._check(result, shapes.output_shape, 'Answer ' + name)
        return copy.deepcopy(result)
