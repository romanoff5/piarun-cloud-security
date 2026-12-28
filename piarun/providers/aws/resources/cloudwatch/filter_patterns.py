"""The security events that the CIS AWS Foundations Benchmark asks to watch, and the filter pattern for each."""
from collections.abc import Iterable


def _any_event(*names, equals=' = '):
    return ' || '.join(f'($.eventName{equals}{name})' for name in names)


def _any_event_of(service, *names):
    return f'($.eventSource = {service}.amazonaws.com) && ({_any_event(*names)})'


_CONDITIONS = {
    'unauthorized_api_calls': '($.errorCode = "*UnauthorizedOperation") || ($.errorCode = "AccessDenied*")',
    'console_login_mfa': '($.eventName = "ConsoleLogin") && ($.additionalEventData.MFAUsed != "Yes")',
    'root_usage': ('$.userIdentity.type = "Root" && $.userIdentity.invokedBy NOT EXISTS '
                   '&& $.eventType != "AwsServiceEvent"'),
    'iam_policy_changes': _any_event(
        'DeleteGroupPolicy', 'DeleteRolePolicy', 'DeleteUserPolicy', 'PutGroupPolicy', 'PutRolePolicy', 'PutUserPolicy',
        'CreatePolicy', 'DeletePolicy', 'CreatePolicyVersion', 'DeletePolicyVersion', 'AttachRolePolicy', 'DetachRolePolicy',
        'AttachUserPolicy', 'DetachUserPolicy', 'AttachGroupPolicy', 'DetachGroupPolicy', equals='='),
    'cloudtrail_configuration_changes': _any_event(
        'CreateTrail', 'UpdateTrail', 'DeleteTrail', 'StartLogging', 'StopLogging'),
    'console_authentication_failures': '($.eventName = ConsoleLogin) && ($.errorMessage = "Failed authentication")',
    'cmk_deletion': _any_event_of('kms', 'DisableKey', 'ScheduleKeyDeletion'),
    's3_policy_changes': _any_event_of(
        's3', 'PutBucketAcl', 'PutBucketPolicy', 'PutBucketCors', 'PutBucketLifecycle', 'PutBucketReplication',
        'DeleteBucketPolicy', 'DeleteBucketReplication'),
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
    'route_table_changes': _any_event(
        'CreateRoute', 'CreateRouteTable', 'ReplaceRoute', 'ReplaceRouteTableAssociation', 'DeleteRouteTable', 'DeleteRoute',
        'DisassociateRouteTable'),
    'vpc_changes': _any_event(
        'CreateVpc', 'DeleteVpc', 'ModifyVpcAttribute', 'AcceptVpcPeeringConnection', 'CreateVpcPeeringConnection',
        'DeleteVpcPeeringConnection', 'RejectVpcPeeringConnection', 'AttachClassicLinkVpc', 'DetachClassicLinkVpc',
        'DisableVpcClassicLink', 'EnableVpcClassicLink'),
}
# Only the exact text counts, because a text that differs a little can mean something else.
CATEGORY_OF_PATTERN = {f'{{ {condition} }}': category for category, condition in _CONDITIONS.items()}


def add_security_categories(metric_filters: Iterable[dict], complete: bool) -> dict[str, bool | None]:
    """Whether each category is watched by one of the filters. A filter that does gets it in its list of categories.

    complete: whether these are all filters. If not, None stands for a category without one, which can be missing here.
    """
    watched = dict.fromkeys(_CONDITIONS, False if complete else None)
    for metric_filter in metric_filters:
        category = CATEGORY_OF_PATTERN.get(metric_filter['pattern'])
        if category:
            watched[category] = True
            metric_filter.setdefault('security_pattern_categories', []).append(category)
    return watched
