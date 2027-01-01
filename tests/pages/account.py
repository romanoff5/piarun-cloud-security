"""A generated AWS account whose resources fill every page of the report.

Some collectors only keep a resource whose ARN has the service, Region and account of the scan, and the generator does not know
them. The forms of the ARNs are those of the Service Authorization Reference, one page for each service:
https://docs.aws.amazon.com/service-authorization/latest/reference/reference_policies_actions-resources-contextkeys.html
"""
import hashlib
import re

from tests.collection.account import GeneratedAccount
from tests.contract.aws_account import ACCOUNT, REGION


NUMBER = re.compile(r'\d+')  # That of the element, which a generated name has after its first word.
# {service: {member: resource part of its ARN}}
ARNS = {
    'backup': {'BackupVaultArn': 'backup-vault:{}', 'BackupPlanArn': 'backup-plan:{}',
               'RestoreTestingPlanArn': 'restore-testing-plan:{}', 'RecoveryPointArn': 'recovery-point:{}'},
    'ecs': {'clusterArns': 'cluster/{}', 'clusterArn': 'cluster/{}', 'taskDefinitionArns': 'task-definition/{}:1',
            'taskDefinitionArn': 'task-definition/{}:1', 'serviceArns': 'service/{}', 'serviceArn': 'service/{}'},
    'eks': {'arn': 'cluster/{}'},
    'network-firewall': {'FirewallArn': 'firewall/{}', 'FirewallPolicyArn': 'firewall-policy/{}',
                         'RuleGroupArn': 'stateful-rulegroup/{}', 'Arn': 'stateful-rulegroup/{}'},
    'wafv2': {'ARN': 'regional/webacl/{0}/{0}', 'WebACLArn': 'regional/webacl/{0}/{0}'},
}


def changed(node, change, name=''):
    """The same tree, in which change(name, value) gives each value that is no structure and no list."""
    if isinstance(node, dict):
        return {member: changed(value, change, member) for member, value in node.items()}
    if isinstance(node, list):
        return [changed(value, change, name) for value in node]
    return change(name, node)


def with_arns(service, answer):
    """ARNs as AWS writes them, and this account wherever an account is named."""
    forms = ARNS.get(service, {})

    def change(name, value):
        if not isinstance(value, str):
            return value
        if name.lower() in ('accountid', 'registryid', 'ownerid'):
            return ACCOUNT
        if name not in forms or f':{service}:' in value:  # What the request named is an ARN of this form already.
            return value
        number, = NUMBER.findall(value.removeprefix(f'arn:aws:iam::{ACCOUNT}:'))[:1]
        return f'arn:aws:{service}:{REGION}:{ACCOUNT}:{forms[name].format(number)}'

    return changed(answer, change)


def own_status(answer, request):
    """Inspector answers for the one account that was asked about, without an error."""
    return {**answer, 'accounts': answer['accounts'][:1], 'failedAccounts': []}


def permission_sets(answer, request):
    """A list of ARNs under a name that does not say so."""
    return {**answer, 'PermissionSets': [f'{request["InstanceArn"]}/ps-{number}' for number in (1, 2)]}


def members(answer, request):
    """Other accounts of the organization, which this one manages."""
    return {**answer, 'members': [{**member, 'accountId': f'{number:012}', 'delegatedAdminAccountId': ACCOUNT,
                                   'relationshipStatus': 'ENABLED'} for number, member in enumerate(answer['members'], 1)]}


def principals(answer, request):
    return {**answer, 'accessEntries': [f'arn:aws:iam::{ACCOUNT}:role/team-{number}' for number in (1, 2)]}


def delegated(answer, request):
    return {**answer, 'delegatedAdmin': {'accountId': ACCOUNT, 'relationshipStatus': 'ENABLED'}}


def policy_arns(answer, request):
    """Firewall policies and rule groups have the same member for their ARN."""
    return {**answer, 'FirewallPolicies': [{**policy, 'Arn': policy['Arn'].replace('stateful-rulegroup', 'firewall-policy')}
                                           for policy in answer['FirewallPolicies']]}


def every(member, **fields):
    """Each element of a list has these values."""
    def correct(answer, request):
        return {**answer, member: [{**element, **fields} for element in answer.get(member, ())]}
    return correct


def scanned_images(answer, request):
    """A digest says how it was made, and each image has its own."""
    return {**answer, 'imageDetails': [
        {**image, 'imageDigest': 'sha256:' + hashlib.sha256(image['imageDigest'].encode()).hexdigest()}
        for image in answer['imageDetails']]}


def described_clusters(answer, request):
    """Each cluster that was asked for, and no failure."""
    return {'clusters': [{**answer['clusters'][0], 'clusterArn': arn} for arn in request['clusters']], 'failures': []}


def described_task(answer, request):
    return {**answer, 'taskDefinition': {**answer['taskDefinition'], 'taskDefinitionArn': request['taskDefinition']}}


CORRECTIONS = {
    'inspector2:BatchGetAccountStatus': own_status,
    'inspector2:ListCoverageStatistics': lambda answer, request: {**answer, 'totalCounts': 4},
    'sso-admin:ListPermissionSets': permission_sets,
    'docdb:DescribeDBClusters': every('DBClusters', Engine='docdb'),
    'docdb:DescribeDBClusterSnapshots': every('DBClusterSnapshots', Engine='docdb', SnapshotType='manual'),
    'inspector2:GetDelegatedAdminAccount': delegated,
    'inspector2:ListMembers': members,
    'eks:DescribeCluster': lambda answer, request: {
        **answer, 'cluster': {**answer['cluster'], 'accessConfig': {'authenticationMode': 'API'}}},
    'eks:ListAccessEntries': principals,
    'network-firewall:ListFirewallPolicies': policy_arns,
    'ecr:DescribeImages': scanned_images,
    'ecs:DescribeClusters': described_clusters,
    'ecs:DescribeTaskDefinition': described_task,
    'sso-admin:ListAccountsForProvisionedPermissionSet': lambda answer, request: {**answer, 'AccountIds': [ACCOUNT]},
    'elb:DescribeLoadBalancers': every('LoadBalancerDescriptions', Scheme='internet-facing'),
    'macie2:GetMacieSession': lambda answer, request: {**answer, 'status': 'ENABLED'},
}


class PagesAccount(GeneratedAccount):
    """Every operation answers with all fields, and every collector accepts the answers."""

    def _generated(self, model, operation, name, parameters):
        answer = with_arns(model.service_name, super()._generated(model, operation, name, parameters))
        return CORRECTIONS.get(name, lambda found, request: found)(answer, parameters)
