"""Every AWS service has its facade, with the arguments that it needs."""
from importlib import import_module
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from ScoutSuite.providers.aws.facade.base import AWSFacade


# name: module and class. The arguments are the session, and then what the group says.
SESSION = {
    'accessanalyzer': ('accessanalyzer', 'AccessAnalyzerFacade'), 'acm': ('acm', 'AcmFacade'),
    'apigateway': ('apigateway', 'APIGatewayFacade'), 'athena': ('athena_audit', 'AthenaAuditFacade'),
    'awslambda': ('awslambda', 'LambdaFacade'), 'bedrock': ('bedrock', 'BedrockFacade'),
    'cloudformation': ('cloudformation', 'CloudFormationFacade'), 'cloudfront': ('cloudfront', 'CloudFrontFacade'),
    'cloudtrail': ('cloudtrail', 'CloudTrailFacade'), 'cloudwatch': ('cloudwatch', 'CloudWatchFacade'),
    'codebuild': ('codebuild', 'CodeBuildFacade'), 'cognito': ('cognito', 'CognitoPublicFacade'),
    'config': ('config', 'ConfigFacade'), 'directconnect': ('directconnect', 'DirectConnectFacade'),
    'docdb': ('docdb', 'DocDBPublicFacade'), 'dynamodb': ('dynamodb', 'DynamoDBFacade'), 'efs': ('efs', 'EFSFacade'),
    'elasticache': ('elasticache', 'ElastiCacheFacade'), 'elb': ('elb', 'ELBFacade'), 'elbv2': ('elbv2', 'ELBv2Facade'),
    'emr': ('emr', 'EMRFacade'), 'eventbridge': ('eventbridge', 'EventBridgeFacade'),
    'glue': ('glue_audit', 'GlueAuditFacade'), 'guardduty': ('guardduty', 'GuardDutyPublicFacade'),
    'iam': ('iam', 'IAMFacade'), 'kinesis': ('kinesis', 'KinesisFacade'), 'kms': ('kms', 'KMSFacade'),
    'macie': ('macie', 'MacieFacade'), 'msk': ('msk', 'MSKFacade'), 'opensearch': ('opensearch', 'OpenSearchFacade'),
    'rds': ('rds', 'RDSFacade'), 'redshift': ('redshift', 'RedshiftFacade'), 'route53': ('route53', 'Route53Facade'),
    's3': ('s3', 'S3Facade'), 'sagemaker': ('sagemaker', 'SageMakerFacade'),
    'secretsmanager': ('secretsmanager', 'SecretsManagerFacade'), 'securityhub': ('securityhub', 'SecurityHubPublicFacade'),
    'ses': ('ses', 'SESFacade'), 'sns': ('sns', 'SNSFacade'), 'sqs': ('sqs', 'SQSFacade'),
    'ssm': ('ssm_public', 'SSMPublicFacade'), 'stepfunctions': ('stepfunctions', 'StepFunctionsFacade')}
ACCOUNT = {
    'backup': ('backup', 'BackupPublicFacade'), 'ec2': ('ec2', 'EC2Facade'), 'ecr': ('ecr_public', 'ECRPublicFacade'),
    'ecs': ('ecs_public', 'ECSPublicFacade'), 'eks': ('eks_public', 'EKSPublicFacade'),
    'identitycenter': ('identitycenter', 'IdentityCenterFacade'), 'inspector2': ('inspector2', 'Inspector2Facade'),
    'networkfirewall': ('networkfirewall', 'NetworkFirewallFacade'), 's3_advanced': ('s3_advanced', 'S3AdvancedFacade'),
    'wafv2': ('wafv2', 'WAFv2PublicFacade')}
PARTITION = {'organizations': ('organizations', 'OrganizationsFacade')}
# These modules are not in this repository. A private installation can add them, and then they replace the public ones.
PRIVATE = {'cognito': 'CognitoFacade', 'docdb': 'DocDBFacade', 'ecr': 'ECRFacade', 'ecs': 'ECSFacade', 'eks': 'EKSFacade',
           'guardduty': 'GuardDutyFacade'}


@pytest.fixture
def facade():
    identity = {'Arn': 'arn:aws-cn:iam::222222222222:user/synthetic'}
    session = SimpleNamespace(client=lambda *_, **__: SimpleNamespace(get_caller_identity=lambda: identity))
    return lambda: AWSFacade(SimpleNamespace(session=session))


@pytest.mark.parametrize('group, extra', [
    (SESSION, set()), (ACCOUNT, {'222222222222'}), (PARTITION, {'222222222222', 'aws-cn'})],
    ids=['session', 'account', 'partition'])
def test_every_service_has_its_facade(facade, group, extra):
    services = facade()
    for name, (module, kind) in group.items():
        found = getattr(services, name)
        place = type(found).__module__.partition('.')[2]  # In ScoutSuite, or in the same folder of piarun.
        assert (place, type(found).__name__) == (f'providers.aws.facade.{module}', kind)
        assert found.session is services.session
        assert extra <= {value for value in vars(found).values() if isinstance(value, str)}, name


def test_there_is_no_other_service(facade):
    services = facade()
    assert set(vars(services)) == {*SESSION, *ACCOUNT, *PARTITION, 'session', 'owner_id', 'partition', 'secret_detector'}
    assert (services.owner_id, services.partition) == ('222222222222', 'aws-cn')


def test_a_private_facade_replaces_the_public_one(facade):
    """Runs in a fresh import, because the modules are looked for when the facade is imported."""
    class Private:
        def __init__(self, session):
            self.session = session

    prefix = 'ScoutSuite.providers.aws.facade.'
    private = {f'{prefix}{name}_private': SimpleNamespace(**{kind: Private}) for name, kind in PRIVATE.items()}
    fresh = {name: module for name, module in sys.modules.items() if name not in (AWSFacade.__module__, prefix + 'base')}
    session = facade().session
    with patch.dict(sys.modules, {**fresh, **private}, clear=True):
        services = import_module(prefix + 'base').AWSFacade(SimpleNamespace(session=session))
    assert all(type(getattr(services, name)) is Private for name in PRIVATE)
    assert type(services.iam).__name__ == 'IAMFacade'


def test_a_private_facade_that_does_not_load_is_not_hidden(monkeypatch, tmp_path):
    (tmp_path / 'eks_private.py').write_text('import synthetic_missing_module', encoding='utf-8')
    package = sys.modules['ScoutSuite.providers.aws.facade']
    monkeypatch.setattr(package, '__path__', [*package.__path__, str(tmp_path)])
    monkeypatch.delitem(sys.modules, AWSFacade.__module__)
    with pytest.raises(ModuleNotFoundError, match='synthetic_missing_module'):
        import_module(AWSFacade.__module__)
