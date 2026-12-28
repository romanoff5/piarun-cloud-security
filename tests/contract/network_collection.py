"""Collects one service of AWS from answers that a test describes by hand."""
from importlib import import_module
from types import SimpleNamespace

import boto3

from piarun.providers.run_context import get_current_run_context
from tests.contract.aws_account import ACCOUNT, REGION, SyntheticAccount
from tests.contract.aws_transport import connected
from tests.contract.test_aws_base import in_run

PACKAGE = 'piarun.providers.aws'
# service: class of the facade, its arguments after the session, and class of the resources
SERVICES = {
    'directconnect': ('DirectConnectFacade', (), 'DirectConnect'),
    'route53': ('Route53Facade', (), 'Route53'),
    'cloudfront': ('CloudFrontFacade', (), 'CloudFront'),
    'elb': ('ELBFacade', (), 'ELB'),
    'elbv2': ('ELBv2Facade', (), 'ELBv2'),
    'ec2': ('EC2Facade', (ACCOUNT,), 'EC2'),
    'vpc': ('EC2Facade', (ACCOUNT,), 'VPC'),
    'acm': ('AcmFacade', (), 'Certificates'),
    'awslambda': ('LambdaFacade', (), 'Lambdas'),
    'cloudformation': ('CloudFormationFacade', (), 'CloudFormation'),
    'cloudtrail': ('CloudTrailFacade', (), 'CloudTrail'),
    'cloudwatch': ('CloudWatchFacade', (), 'CloudWatch'),
    'codebuild': ('CodeBuildFacade', (), 'CodeBuild'),
    'config': ('ConfigFacade', (), 'Config'),
    'dynamodb': ('DynamoDBFacade', (), 'DynamoDB'),
    'efs': ('EFSFacade', (), 'EFS'),
    'elasticache': ('ElastiCacheFacade', (), 'ElastiCache'),
    'emr': ('EMRFacade', (), 'EMR'),
    'rds': ('RDSFacade', (), 'RDS'),
    'redshift': ('RedshiftFacade', (), 'Redshift'),
    'secretsmanager': ('SecretsManagerFacade', (), 'SecretsManager'),
    'ses': ('SESFacade', (), 'SES'),
    'sns': ('SNSFacade', (), 'SNS'),
    'sqs': ('SQSFacade', (), 'SQS'),
}
ASKED = {'vpc': 'ec2'}  # VPC is a part of EC2.
DETECTOR = SimpleNamespace(
    version='synthetic', find=lambda text: ['a masked detection'] if 'password=' in text else [],
    find_in_variables=lambda pairs: [f'environment: {name}' for name, _ in pairs if 'PASSWORD' in name],
    summary=lambda value: f'[redacted: {len(value)} chars]')


def vpc(name, **change):
    return {'VpcId': name, 'CidrBlock': '10.0.0.0/16', 'IsDefault': False, 'State': 'available', 'OwnerId': ACCOUNT, **change}


class OnlyVPCs:
    """The part of EC2 that every service with resources in VPCs asks for."""

    def __init__(self, vpcs):
        self.vpcs = vpcs

    async def get_vpcs(self, _):
        return self.vpcs


def facade_of(service):
    """The facade of a service with a synthetic session, as AWSFacade makes it."""
    name, arguments, _ = SERVICES[service]
    session = boto3.Session('synthetic', 'synthetic', region_name=REGION)
    return getattr(import_module(f'{PACKAGE}.facade.{ASKED.get(service, service)}'), name)(session, *arguments)


def paged(place, token, *contents, truncated=None):
    """An operation with one page for each list. place: name of the list. token: its names in the request and in the answer."""
    asked, answered = token

    def answer(request):
        number = int(request.get(asked) or 0)
        last = number + 1 == len(contents)
        return {place: contents[number], **({} if last else {answered: str(number + 1)}),
                **({truncated: not last} if truncated else {})}
    return answer


def broken_later(answer, token, problem):
    """The same operation, but only its first page can be read."""
    def limited(request):
        if request.get(token):
            raise problem
        return answer(request)
    return limited


def collect(service, answers, region=REGION, vpcs=(), finalize=False):
    """(resources of the service, gaps, account). answers: {service:Operation: answer} for everything that the test needs.

    vpcs: those of the account, for a service that only asks for them.
    finalize: also what a scan does after it has read everything.
    """
    account = SyntheticAccount(answers)

    async def regions(*_, **__):
        return [region]

    async def action():
        facade = SimpleNamespace(partition='aws', owner_id=ACCOUNT, build_region_list=regions,
                                 secret_detector=DETECTOR, ec2=OnlyVPCs(vpcs))
        asked = facade_of(service)
        facade.session = asked.session
        setattr(facade, ASKED.get(service, service), asked)
        resources = getattr(import_module(f'{PACKAGE}.resources.{service}.base'), SERVICES[service][2])(facade)
        await resources.fetch_all()
        if finalize:
            await resources.finalize()
        account.messages = len(get_current_run_context().errors)  # A scan makes a gap from a message without one.
        return resources

    with connected(account):
        found, gaps = in_run(action, service)
    assert account.mistakes == []
    return found, gaps, account
