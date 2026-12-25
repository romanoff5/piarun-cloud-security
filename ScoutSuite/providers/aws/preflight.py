"""Opt-in permission preflight: which policy actions do these credentials lack?

One small request is sent for each policy operation that needs no existing resource. The
answers are discarded; only the operation, Region and outcome are kept. Operations outside
``policy_actions.json`` are never called, so the preflight needs no additional permission.
"""

import asyncio
from collections import Counter, namedtuple

from botocore import xform_name
from botocore.exceptions import ClientError

from ScoutSuite.providers.aws.coverage_matrix import SCOPE_ALIASES
from ScoutSuite.providers.aws.facade.macie import is_macie_disabled_message
from ScoutSuite.providers.aws.facade.securityhub import is_hub_not_subscribed
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils, DENIED_CODES
from ScoutSuite.providers.aws.policy_actions import actions_for, load_operations
from ScoutSuite.providers.utils import run_concurrently

Probe = namedtuple('Probe', 'service operation region parameters')
Result = namedtuple('Result', 'service operation region status')

HOME_REGION = {'aws': 'us-east-1', 'aws-us-gov': 'us-gov-west-1', 'aws-cn': 'cn-north-1'}
# Operations that AWS serves from one Region only.
FIXED_REGION = {'s3control:ListMultiRegionAccessPoints': 'us-west-2'}

# Arguments that keep a probe small, limited to this account, or free of secrets.
PARAMETERS = {
    'cognito-identity:ListIdentityPools': {'MaxResults': 1},
    'cognito-idp:ListUserPools': {'MaxResults': 1},
    'ec2:DescribeImages': {'Owners': ['self']},
    'ec2:DescribeSnapshots': {'OwnerIds': ['self']},
    'glue:GetConnections': {'HidePassword': True},
    'iam:ListPolicies': {'Scope': 'Local'},
    'wafv2:ListWebACLs': {'Scope': 'REGIONAL'},
}
# Operations the SDK accepts without arguments, but that cannot answer the question that way.
NOT_PROBED = {
    'cloudformation:GetTemplate': 'needs a stack',
    'efs:DescribeMountTargets': 'needs a file system',
    'elbv2:DescribeListeners': 'needs a load balancer',
    'kinesis:DescribeStreamSummary': 'needs a stream',
    'iam:GenerateCredentialReport': 'starts a new report; the preflight only reads',
    'iam:GetCredentialReport': 'returns the whole credential report',
    'iam:GetLoginProfile': 'without a user it asks about the caller',
    'iam:GetUser': 'without a user it asks about the caller',
    'iam:ListAccessKeys': 'without a user it asks about the caller',
    'iam:ListMFADevices': 'without a user it asks about the caller',
    'network-firewall:DescribeFirewall': 'needs a firewall',
    'network-firewall:DescribeFirewallPolicy': 'needs a firewall policy',
    'network-firewall:DescribeLoggingConfiguration': 'needs a firewall',
    'network-firewall:DescribeRuleGroup': 'needs a rule group',
    'wafv2:GetWebACL': 'needs a web ACL',
}
# SDK services whose name differs from the ScoutSuite service that uses them.
SERVICES = dict(SCOPE_ALIASES, **{
    'account': 'organizations', 'identitystore': 'identitycenter',
    'resourcegroupstaggingapi': 'backup', 'sso-admin': 'identitycenter',
})
# Operations that other ScoutSuite services need too.
SHARED = {
    'ec2:DescribeInstances': {'ssm'},
    'ec2:DescribeManagedPrefixLists': {'elbv2'},
    'ec2:DescribeRouteTables': {'networkfirewall'},
    'ec2:DescribeVpcs': {'elb', 'elbv2', 'rds', 'redshift'},
}
ALWAYS = {'ec2:DescribeRegions', 'sts:GetCallerIdentity'}

# The credentials or Region were rejected; this says nothing about the policy.
CREDENTIAL_CODES = {
    'AuthFailure', 'ExpiredToken', 'ExpiredTokenException', 'InvalidClientTokenId', 'InvalidToken',
    'OptInRequired', 'RequestExpired', 'SignatureDoesNotMatch', 'UnrecognizedClientException',
}
# The call was authorized; the account simply has no such configuration.
ABSENT_MARKERS = ('NotFound', 'NoSuch', 'NotInUse', 'DoesNotExist')


def scout_services(name):
    """ScoutSuite services that need one 'sdk-service:Operation'."""
    service = name.split(':')[0]
    owners = {SERVICES.get(service, service)} | SHARED.get(name, set())
    return owners | {'vpc'} if service == 'ec2' else owners


def _page_limit(client, operation):
    """The operation's page-size argument, set as low as the service accepts."""
    method = xform_name(operation)
    if not client.can_paginate(method):
        return {}
    model = client.meta.service_model.operation_model(operation)
    key = client.get_paginator(method)._pagination_cfg.get('limit_key')
    shape = model.input_shape.members.get(key) if key and model.input_shape else None
    if shape is None:
        return {}
    # EC2 requires at least 5 and the "MaxRecords" services at least 20; the models omit both limits.
    size = max(20 if key == 'MaxRecords' else 5, int(shape.metadata.get('min') or 0))
    size = min(size, int(shape.metadata.get('max') or size))
    return {key: str(size) if shape.type_name == 'string' else size}


def build_probes(session, account_id, partition='aws', services=None, regions=()):
    """Return (probes, {operation: reason it is not probed}) for the selected ScoutSuite services."""
    selected = None if services is None else set(services)
    home = HOME_REGION.get(partition, 'us-east-1')
    wanted = list(dict.fromkeys(regions or ())) or [getattr(session, 'region_name', None) or home]
    probes, skipped = [], {}
    for name in sorted(load_operations()):
        if selected is not None and name not in ALWAYS and not scout_services(name) & selected:
            continue
        service, operation = name.split(':')
        if name in NOT_PROBED:
            skipped[name] = NOT_PROBED[name]
            continue
        model = session._session.get_service_model(service).operation_model(operation)
        required = set(model.input_shape.required_members) if model.input_shape else set()
        parameters = dict(PARAMETERS.get(name, {}))
        if 'AccountId' in required:
            parameters['AccountId'] = account_id
        if required - set(parameters):
            skipped[name] = 'needs an existing resource'
            continue
        offered = session.get_available_regions(service, partition)
        if name in FIXED_REGION:
            targets = [FIXED_REGION[name]] if partition == 'aws' else []
        elif offered:
            targets = [region for region in wanted if region in offered]
            targets = targets or ([home] if home in offered else [])
        else:
            targets = [home]
        if not targets:
            skipped[name] = 'not offered in the selected Regions'
        probes += [Probe(service, operation, region, parameters) for region in targets]
    return probes, skipped


def classify_error(error):
    """'denied', 'allowed', 'not_enabled' or 'unverified'. An unclear answer is never 'allowed'."""
    if not isinstance(error, ClientError):
        return 'unverified'
    details = error.response.get('Error', {})
    code = str(details.get('Code') or '')
    if is_macie_disabled_message(error) or (code == 'InvalidAccessException' and is_hub_not_subscribed(error)):
        return 'not_enabled'
    if code in CREDENTIAL_CODES:
        return 'unverified'
    if code in DENIED_CODES or error.response.get('ResponseMetadata', {}).get('HTTPStatusCode') in (401, 403):
        return 'denied'
    if any(marker in code for marker in ABSENT_MARKERS):
        return 'allowed'
    return 'unverified'


async def _run_probe(session, probe):
    client = AWSFacadeUtils.get_client(probe.service, session, probe.region)
    if client is None:
        return Result(probe.service, probe.operation, probe.region, 'unverified')
    try:
        parameters = {**_page_limit(client, probe.operation), **probe.parameters}
        await run_concurrently(lambda: getattr(client, xform_name(probe.operation))(**parameters))
        status = 'allowed'
    except Exception as error:
        status = classify_error(error)
    return Result(probe.service, probe.operation, probe.region, status)


async def run_preflight(session, account_id, partition='aws', services=None, regions=()):
    probes, skipped = build_probes(session, account_id, partition, services, regions)
    results = await asyncio.gather(*(_run_probe(session, probe) for probe in probes))
    return {'results': sorted(results), 'not_checked': skipped}


def format_report(outcome):
    """Console lines: operation and action names only, never SDK messages."""
    results = outcome['results']
    counts = Counter(result.status for result in results)
    lines = [f"Permission preflight: {len(results)} checks, {counts['allowed']} allowed, {counts['denied']} denied, "
             f"{counts['unverified']} unverified, {counts['not_enabled']} for services that are not enabled"]
    for status, title in (('denied', 'Denied'), ('unverified', 'Unverified (no clear answer from AWS)')):
        rows = {}
        for result in results:
            if result.status == status:
                for action in actions_for(result.service, result.operation):
                    rows.setdefault(action, set()).add(result.region)
        if rows:
            lines.append(title + ':')
            lines += [f"  {action} ({', '.join(sorted(regions))})" for action, regions in sorted(rows.items())]
    if counts['denied']:
        lines.append('Compare with docs/aws-policy. A denial can also come from an organization policy, or from an '
                     'operation that only the management or delegated administrator account may call.')
    lines.append(f"Not checked: {len(outcome['not_checked'])} operations that need an existing resource or would do "
                 'more than a small read. A clean preflight does not prove that a scan will be complete.')
    return lines


def exit_code(outcome):
    """0 only when every check was answered and none was denied."""
    results = outcome['results']
    return 0 if results and all(result.status in ('allowed', 'not_enabled') for result in results) else 201
