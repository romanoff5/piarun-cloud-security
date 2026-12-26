"""Answers of AWS operations with every field that the service model of the SDK knows.

A collector that loses a field cannot be noticed with samples that somebody wrote from memory. These have all fields, and
values that differ by name, element and page, so that a mixed-up field is noticed too. Nothing here knows the scanner.
"""
import datetime
import functools
import json
import re
import zlib

from botocore.session import Session

from tests.contract.aws_account import ACCOUNT


MOMENT = datetime.datetime(2020, 1, 2, 3, 4, 5, tzinfo=datetime.timezone.utc)  # Old enough for every limit in days.
IDS = {'InstanceId': 'i-', 'VpcId': 'vpc-', 'SubnetId': 'subnet-', 'GroupId': 'sg-', 'VolumeId': 'vol-', 'SnapshotId': 'snap-',
       'ImageId': 'ami-', 'NetworkInterfaceId': 'eni-', 'NetworkAclId': 'acl-',
       'SecurityGroupId': 'sg-', 'SecurityGroups': 'sg-', 'SecurityGroupIds': 'sg-', 'securityGroupIds': 'sg-',
       'VpcSecurityGroupId': 'sg-',
       'Subnets': 'subnet-', 'SubnetIds': 'subnet-', 'SubnetIdentifier': 'subnet-', 'vpcId': 'vpc-', 'VPCId': 'vpc-'}
POLICY = json.dumps({'Version': '2012-10-17', 'Statement': [
    {'Sid': 'Read', 'Effect': 'Allow', 'Principal': {'AWS': f'arn:aws:iam::{ACCOUNT}:root'}, 'Action': ['s3:GetObject'],
     'Resource': ['arn:aws:s3:::reports/*'], 'Condition': {'Bool': {'aws:SecureTransport': 'true'}}}]})
# Texts with JSON in them.
POLICIES = ('policy', 'policydocument', 'document', 'stackpolicybody', 'resourcepolicy', 'policies')
NAMING = ('name', 'arn', 'id', 'url', 'identifier')  # Ends of member names that say which resource it is.


def number_of(text, limit):
    """A number from 0 to limit - 1 that is always the same for a text."""
    return zlib.crc32(text.encode()) % limit


@functools.cache
def paging(service, operation):
    try:
        return Session().get_paginator_model(service).get_paginator(operation)
    except (ValueError, LookupError):  # The service has no list of paged operations, or this one is not paged.
        return None


def names_in(value):
    """The names of one or more members: 'A', ['A', 'B'] or 'A || B[-1].C'."""
    return [name.split('||')[0].strip() for name in (value if isinstance(value, list) else [value] if value else [])]


def put(answer, path, value):
    """Set the member at a dotted path, or remove it if the value is None."""
    *parents, last = path.split('.')
    for name in parents:
        answer = answer.setdefault(name, {})
    if value is None:
        answer.pop(last, None)
    else:
        answer[last] = value


class Answer:
    """Builds one answer. given: what the request named, and the answer is about it. sparse: only what must be there."""

    def __init__(self, given, sparse=False):
        self.given = {name.lower(): value for name, value in given.items() if isinstance(value, str)}
        self.subject = json.dumps(self.given, sort_keys=True)  # Values other than names differ by what was asked about.
        self.sparse = sparse
        numbers = [found.group(1) for found in map(re.compile(r'[-/0](\d\d)x*$').search, self.given.values()) if found]
        self.about = numbers[0] if numbers else None  # What is not in a list belongs to the resource that was asked about.

    def value(self, shape, name, tag, above=()):
        return getattr(self, '_' + shape.type_name, self._number)(shape, name, tag, above)

    def _wanted(self, shape, above):
        """The members of a structure that the answer has. Of a union, AWS sends exactly one."""
        members = list(shape.members.items())
        if shape.name in above:  # A shape that contains itself ends here.
            return [(name, member) for name, member in members if name in shape.required_members]
        if getattr(shape, 'is_tagged_union', False):
            return members[:1]
        if not self.sparse or not above:
            return members
        return [(name, member) for name, member in members
                if name in shape.required_members or name.lower().endswith(NAMING) and member.type_name == 'string']

    def _structure(self, shape, name, tag, above):
        return {member: self.value(inner, member, tag, (*above, shape.name)) for member, inner in self._wanted(shape, above)}

    def _list(self, shape, name, tag, above):
        count = max(2 if len(above) == 1 else 1, shape.metadata.get('min', 1))
        if shape.member.name in above and not shape.metadata.get('min'):
            return []
        return [self.value(shape.member, name, f'{tag}{number}', above) for number in range(1, count + 1)]

    def _map(self, shape, name, tag, above):
        keys = shape.key.enum or [f'{name}-key-{tag}'.ljust(shape.key.metadata.get('min', 0), 'x')]
        return {key: self.value(shape.value, key if shape.key.enum else name, tag, above) for key in keys}

    def _string(self, shape, name, tag, above):
        if above and name.lower() in self.given:
            return self.given[name.lower()]
        if name.lower().endswith(POLICIES):
            return POLICY
        if shape.enum:
            return shape.enum[self._some(name + tag, len(shape.enum))]
        if name in IDS or name.lower().endswith(NAMING):
            return self._naming(shape, name, self.about or tag if len(tag) == 1 else tag[:2])
        return f'{name}-{tag}-{self._some(name, 1000)}'.ljust(shape.metadata.get('min', 0), 'x')

    def _naming(self, shape, name, tag):
        """The same resources have the same names in every answer, so that a reference leads somewhere."""
        if name in IDS:
            return IDS[name] + tag.rjust(max(8, shape.metadata.get('min', 0) - len(IDS[name])), '0')
        kind = name[:-3].lower() or 'resource'
        text = f'arn:aws:iam::{ACCOUNT}:{kind}/{tag}' if name.lower().endswith('arn') else f'{name}-{tag}'
        return text.ljust(shape.metadata.get('min', 0), 'x')

    def _some(self, text, limit):
        return number_of(self.subject + text, limit)

    def _timestamp(self, shape, name, tag, above):
        return MOMENT + datetime.timedelta(days=self._some(name + tag, 300))

    def _boolean(self, shape, name, tag, above):
        return bool(self._some(name + tag, 2))

    def _blob(self, shape, name, tag, above):
        return f'{name}-{tag}'.encode()

    def _number(self, shape, name, tag, above):
        lowest = shape.metadata.get('min', 1)
        value = lowest + self._some(name + tag, 90)
        value = min(value, shape.metadata.get('max', value))
        return value if shape.type_name in ('integer', 'long') else float(value)


def page_of(model, operation, parameters):
    """1 or 2, or 0 if AWS returns everything at once."""
    pages = paging(model.service_name, operation)
    return pages and 1 + any(token in parameters for token in names_in(pages['input_token'])) or 0


def answer(model, operation, parameters, sparse=False):
    """The answer for one request: the first or the second and last page, if AWS returns this operation in pages."""
    shape, pages = model.operation_model(operation).output_shape, paging(model.service_name, operation)
    if shape is None:
        return {}
    tokens = names_in(pages and pages['input_token'])
    page = page_of(model, operation, parameters) or 1
    given = {name: value for name, value in parameters.items() if name not in tokens}
    result = Answer(given, sparse).value(shape, '', str(page))
    _one_page_only(result, shape)
    if pages:
        for token in names_in(pages['output_token']):
            put(result, token, 'second-page'.ljust(40, '-') if page == 1 else None)
        if pages.get('more_results'):
            put(result, pages['more_results'], page == 1)
    return result


def _one_page_only(result, shape):
    """Nothing in the answer says that there is more."""
    for member in ('NextToken', 'nextToken', 'Marker', 'NextMarker', 'NextPageToken', 'nextPageToken'):
        if member not in shape.required_members:
            result.pop(member, None)
    for flag in ('IsTruncated', 'Truncated', 'HasMoreStreams'):
        if flag in result:
            result[flag] = False
