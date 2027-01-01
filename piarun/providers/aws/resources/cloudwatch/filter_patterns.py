"""The security events that the CIS AWS Foundations Benchmark asks to watch, and the filter patterns for each."""
from collections.abc import Iterable
import re


def _any_event(*names):
    return ' || '.join(f'($.eventName = {name})' for name in names)


def _any_event_of(service, *names):
    return f'($.eventSource = {service}.amazonaws.com) && ({_any_event(*names)})'


_IAM_EVENTS = (
    'DeleteGroupPolicy', 'DeleteRolePolicy', 'DeleteUserPolicy', 'PutGroupPolicy', 'PutRolePolicy', 'PutUserPolicy',
    'CreatePolicy', 'DeletePolicy', 'CreatePolicyVersion', 'DeletePolicyVersion', 'AttachRolePolicy', 'DetachRolePolicy',
    'AttachUserPolicy', 'DetachUserPolicy', 'AttachGroupPolicy', 'DetachGroupPolicy')
_ROUTE_EVENTS = (
    'CreateRoute', 'CreateRouteTable', 'ReplaceRoute', 'ReplaceRouteTableAssociation', 'DeleteRouteTable', 'DeleteRoute',
    'DisassociateRouteTable')
_S3_CHANGES = ('PutBucketAcl', 'PutBucketPolicy', 'PutBucketCors', 'PutBucketLifecycle', 'PutBucketReplication')
_CONDITIONS = {
    'unauthorized_api_calls': '($.errorCode = "*UnauthorizedOperation") || ($.errorCode = "AccessDenied*")',
    'console_login_mfa': '($.eventName = "ConsoleLogin") && ($.additionalEventData.MFAUsed != "Yes")',
    'root_usage': ('$.userIdentity.type = "Root" && $.userIdentity.invokedBy NOT EXISTS '
                   '&& $.eventType != "AwsServiceEvent"'),
    'iam_policy_changes': _any_event(*_IAM_EVENTS),
    'cloudtrail_configuration_changes': _any_event(
        'CreateTrail', 'UpdateTrail', 'DeleteTrail', 'StartLogging', 'StopLogging'),
    'console_authentication_failures': '($.eventName = ConsoleLogin) && ($.errorMessage = "Failed authentication")',
    'cmk_deletion': _any_event_of('kms', 'DisableKey', 'ScheduleKeyDeletion'),
    's3_policy_changes': _any_event_of(
        's3', *_S3_CHANGES, 'DeleteBucketPolicy', 'DeleteBucketReplication'),
    'aws_configuration_changes': _any_event_of(
        'config', 'StopConfigurationRecorder', 'DeleteDeliveryChannel', 'PutDeliveryChannel', 'PutConfigurationRecorder'),
    'security_group_changes': _any_event(
        'AuthorizeSecurityGroupIngress', 'AuthorizeSecurityGroupEgress', 'RevokeSecurityGroupIngress',
        'RevokeSecurityGroupEgress', 'CreateSecurityGroup', 'DeleteSecurityGroup'),
    'nacl_changes': _any_event(
        'CreateNetworkAcl', 'CreateNetworkAclEntry', 'DeleteNetworkAcl', 'DeleteNetworkAclEntry', 'ReplaceNetworkAclEntry',
        'ReplaceNetworkAclAssociation'),
    'network_gateways_changes': _any_event(
        'CreateCustomerGateway', 'DeleteCustomerGateway', 'AttachInternetGateway', 'CreateInternetGateway',
        'DeleteInternetGateway', 'DetachInternetGateway'),
    'route_table_changes': _any_event(*_ROUTE_EVENTS),
    'vpc_changes': _any_event(
        'CreateVpc', 'DeleteVpc', 'ModifyVpcAttribute', 'AcceptVpcPeeringConnection', 'CreateVpcPeeringConnection',
        'DeleteVpcPeeringConnection', 'RejectVpcPeeringConnection', 'AttachClassicLinkVpc', 'DetachClassicLinkVpc',
        'DisableVpcClassicLink', 'EnableVpcClassicLink'),
}
EVENTS = tuple(_CONDITIONS)
# AWS gives another pattern for these four events. Like those above, except for spaces, for the other ten (X-86).
# https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html, CloudWatch.3, .4, .8 and .13
_CONDITIONS_OF_AWS = {
    'console_login_mfa': (_CONDITIONS['console_login_mfa'] + ' && ($.userIdentity.type = "IAMUser")'
                          ' && ($.responseElements.ConsoleLogin = "Success")'),
    'iam_policy_changes': _any_event_of('iam', *_IAM_EVENTS),
    's3_policy_changes': _any_event_of(
        's3', *_S3_CHANGES, 'DeleteBucketPolicy', 'DeleteBucketCors', 'DeleteBucketLifecycle', 'DeleteBucketReplication'),
    'route_table_changes': _any_event_of('ec2', *_ROUTE_EVENTS),
}
_VALUE = re.compile(r'("(?:[^"\\]|\\.)*")')  # In quotation marks, where a space is part of the value.
_SPACES = re.compile(r'\s+')
_NEEDED_SPACE = re.compile(r'(?<=\w) (?=\w)')


def _without_spaces(pattern: str) -> str:
    """The pattern without spaces that mean nothing. One stays between two words, as in NOT EXISTS."""
    parts = _VALUE.split(pattern)  # Every second part is a value.
    for number in range(0, len(parts), 2):
        words = _NEEDED_SPACE.split(_SPACES.sub(' ', parts[number]))
        parts[number] = ' '.join(word.replace(' ', '') for word in words)
    return ''.join(parts)


# Apart from such spaces only the exact text counts, because a text that differs a little can mean something else.
CATEGORY_OF_PATTERN = {_without_spaces(f'{{{condition}}}'): category
                       for known in (_CONDITIONS, _CONDITIONS_OF_AWS) for category, condition in known.items()}


def add_security_categories(metric_filters: Iterable[dict], complete: bool) -> dict[str, bool | None]:
    """Whether each category is watched by one of the filters. A filter that does gets it in its list of categories.

    complete: whether these are all filters. If not, None stands for a category without one, which can be missing here.
    """
    watched = dict.fromkeys(_CONDITIONS, False if complete else None)
    for metric_filter in metric_filters:
        category = CATEGORY_OF_PATTERN.get(_without_spaces(metric_filter['pattern'] or ''))
        if category:
            watched[category] = True
            metric_filter.setdefault('security_pattern_categories', []).append(category)
    return watched
