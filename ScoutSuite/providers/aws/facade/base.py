"""The services of an AWS account, each with the facade that asks for its resources."""
from importlib import import_module

from ScoutSuite.bridge import aws_collectors
from ScoutSuite.bridge.aws_base import AWSBaseFacade, build_region_list, get_aws_account_id, get_partition_name
from ScoutSuite.providers.aws.resources.secret_detection import (
    DETECTOR_VERSION, detect_in_text, detect_in_variables, summarize_variable)

# The collectors in piarun get the detector from the program, because its patterns are inherited.
SECRET_DETECTOR = aws_collectors.SecretDetector(DETECTOR_VERSION, detect_in_text, detect_in_variables, summarize_variable)
ACCOUNT = ('owner_id',)
# service: module in this folder or the same one of piarun, class, and the attributes of AWSFacade after the session.
SERVICES = {
    'accessanalyzer': ('accessanalyzer', 'AccessAnalyzerFacade', ()),
    'acm': ('acm', 'AcmFacade', ()),
    'apigateway': ('apigateway', 'APIGatewayFacade', ()),
    'athena': ('athena_audit', 'AthenaAuditFacade', ()),
    'awslambda': ('awslambda', 'LambdaFacade', ()),
    'backup': ('backup', 'BackupPublicFacade', ACCOUNT),
    'bedrock': ('bedrock', 'BedrockFacade', ()),
    'cloudformation': ('cloudformation', 'CloudFormationFacade', ()),
    'cloudfront': ('cloudfront', 'CloudFrontFacade', ()),
    'cloudtrail': ('cloudtrail', 'CloudTrailFacade', ()),
    'cloudwatch': ('cloudwatch', 'CloudWatchFacade', ()),
    'codebuild': ('codebuild', 'CodeBuildFacade', ()),
    'cognito': ('cognito', 'CognitoPublicFacade', ()),
    'config': ('config', 'ConfigFacade', ()),
    'directconnect': ('directconnect', 'DirectConnectFacade', ()),
    'docdb': ('docdb', 'DocDBPublicFacade', ()),
    'dynamodb': ('dynamodb', 'DynamoDBFacade', ()),
    'ec2': ('ec2', 'EC2Facade', ACCOUNT),
    'ecr': ('ecr_public', 'ECRPublicFacade', ACCOUNT),
    'ecs': ('ecs_public', 'ECSPublicFacade', ACCOUNT),
    'efs': ('efs', 'EFSFacade', ()),
    'eks': ('eks_public', 'EKSPublicFacade', ACCOUNT),
    'elasticache': ('elasticache', 'ElastiCacheFacade', ()),
    'elb': ('elb', 'ELBFacade', ()),
    'elbv2': ('elbv2', 'ELBv2Facade', ()),
    'emr': ('emr', 'EMRFacade', ()),
    'eventbridge': ('eventbridge', 'EventBridgeFacade', ()),
    'glue': ('glue_audit', 'GlueAuditFacade', ()),
    'guardduty': ('guardduty', 'GuardDutyPublicFacade', ()),
    'iam': ('iam', 'IAMFacade', ()),
    'identitycenter': ('identitycenter', 'IdentityCenterFacade', ACCOUNT),
    'inspector2': ('inspector2', 'Inspector2Facade', ACCOUNT),
    'kinesis': ('kinesis', 'KinesisFacade', ()),
    'kms': ('kms', 'KMSFacade', ()),
    'macie': ('macie', 'MacieFacade', ()),
    'msk': ('msk', 'MSKFacade', ()),
    'networkfirewall': ('networkfirewall', 'NetworkFirewallFacade', ACCOUNT),
    'opensearch': ('opensearch', 'OpenSearchFacade', ()),
    'organizations': ('organizations', 'OrganizationsFacade', ('partition', 'owner_id')),
    'rds': ('rds', 'RDSFacade', ()),
    'redshift': ('redshift', 'RedshiftFacade', ()),
    'route53': ('route53', 'Route53Facade', ()),
    's3': ('s3', 'S3Facade', ()),
    's3_advanced': ('s3_advanced', 'S3AdvancedFacade', ACCOUNT),
    'sagemaker': ('sagemaker', 'SageMakerFacade', ()),
    'secretsmanager': ('secretsmanager', 'SecretsManagerFacade', ()),
    'securityhub': ('securityhub', 'SecurityHubPublicFacade', ()),
    'ses': ('ses', 'SESFacade', ()),
    'sns': ('sns', 'SNSFacade', ()),
    'sqs': ('sqs', 'SQSFacade', ()),
    'ssm': ('ssm_public', 'SSMPublicFacade', ()),
    'stepfunctions': ('stepfunctions', 'StepFunctionsFacade', ()),
    'wafv2': ('wafv2', 'WAFv2PublicFacade', ACCOUNT)}
# Classes of the modules <service>_private, which a private installation can add. They replace the public ones.
PRIVATE = {'cognito': 'CognitoFacade', 'docdb': 'DocDBFacade', 'ecr': 'ECRFacade', 'ecs': 'ECSFacade', 'eks': 'EKSFacade',
           'guardduty': 'GuardDutyFacade'}


def _private_class(service):
    """The private class of a service, or None if its module is not installed."""
    name = f'{__package__}.{service}_private'
    try:
        module = import_module(name)
    except ModuleNotFoundError as error:
        if error.name != name:  # The module is there, and something that it needs is not.
            raise
        return None
    return getattr(module, PRIVATE[service])


def _public_class(module, name):
    """The class from piarun, or from this folder as long as its module has not moved."""
    return getattr(aws_collectors, name, None) or getattr(import_module(f'{__package__}.{module}'), name)


def _facades():
    """The class of every service, and the attributes that it gets after the session."""
    private = {service: _private_class(service) for service in PRIVATE}
    return {service: (private[service], ()) if private.get(service)
            else (_public_class(module, name), arguments)
            for service, (module, name, arguments) in SERVICES.items()}


FACADES = _facades()


class AWSFacade(AWSBaseFacade):
    """Has one attribute for each service of the table."""

    def __init__(self, credentials):
        super().__init__(credentials.session)
        self.owner_id = get_aws_account_id(self.session)
        self.partition = get_partition_name(self.session)
        self.secret_detector = SECRET_DETECTOR
        for service, (facade, arguments) in FACADES.items():
            setattr(self, service, facade(self.session, *(getattr(self, argument) for argument in arguments)))

    async def build_region_list(self, service, chosen_regions=None, excluded_regions=None, partition_name='aws'):
        """The Regions of a service that the user wants and that are switched on in the account."""
        return await build_region_list(self.session, service, chosen_regions, excluded_regions, partition_name)
