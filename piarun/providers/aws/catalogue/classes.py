"""The Python classes of each service: the collector of its resources, and the facade that asks AWS for them."""
from typing import NamedTuple

from piarun.providers.aws.facade.accessanalyzer import AccessAnalyzerFacade
from piarun.providers.aws.facade.acm import AcmFacade
from piarun.providers.aws.facade.apigateway import APIGatewayFacade
from piarun.providers.aws.facade.athena_audit import AthenaAuditFacade
from piarun.providers.aws.facade.awslambda import LambdaFacade
from piarun.providers.aws.facade.backup import BackupPublicFacade
from piarun.providers.aws.facade.bedrock import BedrockFacade
from piarun.providers.aws.facade.cloudformation import CloudFormationFacade
from piarun.providers.aws.facade.cloudfront import CloudFrontFacade
from piarun.providers.aws.facade.cloudtrail import CloudTrailFacade
from piarun.providers.aws.facade.cloudwatch import CloudWatchFacade
from piarun.providers.aws.facade.codebuild import CodeBuildFacade
from piarun.providers.aws.facade.cognito import CognitoPublicFacade
from piarun.providers.aws.facade.config import ConfigFacade
from piarun.providers.aws.facade.directconnect import DirectConnectFacade
from piarun.providers.aws.facade.docdb import DocDBPublicFacade
from piarun.providers.aws.facade.dynamodb import DynamoDBFacade
from piarun.providers.aws.facade.ec2 import EC2Facade
from piarun.providers.aws.facade.ecr_public import ECRPublicFacade
from piarun.providers.aws.facade.ecs_public import ECSPublicFacade
from piarun.providers.aws.facade.efs import EFSFacade
from piarun.providers.aws.facade.eks_public import EKSPublicFacade
from piarun.providers.aws.facade.elasticache import ElastiCacheFacade
from piarun.providers.aws.facade.elb import ELBFacade
from piarun.providers.aws.facade.elbv2 import ELBv2Facade
from piarun.providers.aws.facade.emr import EMRFacade
from piarun.providers.aws.facade.eventbridge import EventBridgeFacade
from piarun.providers.aws.facade.glue_audit import GlueAuditFacade
from piarun.providers.aws.facade.guardduty import GuardDutyPublicFacade
from piarun.providers.aws.facade.iam import IAMFacade
from piarun.providers.aws.facade.identitycenter import IdentityCenterFacade
from piarun.providers.aws.facade.inspector2 import Inspector2Facade
from piarun.providers.aws.facade.kinesis import KinesisFacade
from piarun.providers.aws.facade.kms import KMSFacade
from piarun.providers.aws.facade.macie import MacieFacade
from piarun.providers.aws.facade.msk import MSKFacade
from piarun.providers.aws.facade.networkfirewall import NetworkFirewallFacade
from piarun.providers.aws.facade.opensearch import OpenSearchFacade
from piarun.providers.aws.facade.organizations import OrganizationsFacade
from piarun.providers.aws.facade.rds import RDSFacade
from piarun.providers.aws.facade.redshift import RedshiftFacade
from piarun.providers.aws.facade.route53 import Route53Facade
from piarun.providers.aws.facade.s3 import S3Facade
from piarun.providers.aws.facade.s3_advanced import S3AdvancedFacade
from piarun.providers.aws.facade.sagemaker import SageMakerFacade
from piarun.providers.aws.facade.secretsmanager import SecretsManagerFacade
from piarun.providers.aws.facade.securityhub import SecurityHubPublicFacade
from piarun.providers.aws.facade.ses import SESFacade
from piarun.providers.aws.facade.sns import SNSFacade
from piarun.providers.aws.facade.sqs import SQSFacade
from piarun.providers.aws.facade.ssm_public import SSMPublicFacade
from piarun.providers.aws.facade.stepfunctions import StepFunctionsFacade
from piarun.providers.aws.facade.wafv2 import WAFv2PublicFacade
from piarun.providers.aws.resources.accessanalyzer.base import AccessAnalyzer
from piarun.providers.aws.resources.acm.base import Certificates
from piarun.providers.aws.resources.apigateway.base import APIGateway
from piarun.providers.aws.resources.athena_audit import AthenaAudit
from piarun.providers.aws.resources.awslambda.base import Lambdas
from piarun.providers.aws.resources.backup.base import BackupPublic
from piarun.providers.aws.resources.bedrock.base import BedrockPublic
from piarun.providers.aws.resources.cloudformation.base import CloudFormation
from piarun.providers.aws.resources.cloudfront.base import CloudFront
from piarun.providers.aws.resources.cloudtrail.base import CloudTrail
from piarun.providers.aws.resources.cloudwatch.base import CloudWatch
from piarun.providers.aws.resources.codebuild.base import CodeBuild
from piarun.providers.aws.resources.cognito.base import CognitoPublic
from piarun.providers.aws.resources.config.base import Config
from piarun.providers.aws.resources.directconnect.base import DirectConnect
from piarun.providers.aws.resources.docdb.base import DocDBPublic
from piarun.providers.aws.resources.dynamodb.base import DynamoDB
from piarun.providers.aws.resources.ec2.base import EC2
from piarun.providers.aws.resources.ecr_public.base import ECRPublic
from piarun.providers.aws.resources.ecs_public.base import ECSPublic
from piarun.providers.aws.resources.efs.base import EFS
from piarun.providers.aws.resources.eks_public.base import EKSPublic
from piarun.providers.aws.resources.elasticache.base import ElastiCache
from piarun.providers.aws.resources.elb.base import ELB
from piarun.providers.aws.resources.elbv2.base import ELBv2
from piarun.providers.aws.resources.emr.base import EMR
from piarun.providers.aws.resources.eventbridge.base import EventBridge
from piarun.providers.aws.resources.glue_audit import GlueAudit
from piarun.providers.aws.resources.guardduty.base import GuardDutyPublic
from piarun.providers.aws.resources.iam.base import IAM
from piarun.providers.aws.resources.identitycenter.base import IdentityCenter
from piarun.providers.aws.resources.inspector2.base import Inspector2
from piarun.providers.aws.resources.kinesis.base import Kinesis
from piarun.providers.aws.resources.kms.base import KMS
from piarun.providers.aws.resources.macie.base import MaciePublic
from piarun.providers.aws.resources.msk.base import MSK
from piarun.providers.aws.resources.networkfirewall.base import NetworkFirewallPublic
from piarun.providers.aws.resources.opensearch.base import OpenSearch
from piarun.providers.aws.resources.organizations.base import Organizations
from piarun.providers.aws.resources.rds.base import RDS
from piarun.providers.aws.resources.redshift.base import Redshift
from piarun.providers.aws.resources.route53.base import Route53
from piarun.providers.aws.resources.s3.base import S3
from piarun.providers.aws.resources.sagemaker.base import SageMaker
from piarun.providers.aws.resources.secretsmanager.base import SecretsManager
from piarun.providers.aws.resources.securityhub.base import SecurityHubPublic
from piarun.providers.aws.resources.ses.base import SES
from piarun.providers.aws.resources.sns.base import SNS
from piarun.providers.aws.resources.sqs.base import SQS
from piarun.providers.aws.resources.ssm.base import SSMPublic
from piarun.providers.aws.resources.stepfunctions.base import StepFunctions
from piarun.providers.aws.resources.vpc.base import VPC
from piarun.providers.aws.resources.wafv2.base import WAFv2Public

ACCOUNT = ('owner_id',)


class Classes(NamedTuple):
    """A service without a facade of its own uses those of other services."""

    collector: type  # Gets the object that has all facades.
    facade: type | None = None  # Gets the session, and then the fields of that object in `needs`.
    needs: tuple[str, ...] = ()


# The services start in this order, and the report names them in it.
CLASSES = {
    'acm': Classes(Certificates, AcmFacade),
    'athena': Classes(AthenaAudit, AthenaAuditFacade),
    'glue': Classes(GlueAudit, GlueAuditFacade),
    'accessanalyzer': Classes(AccessAnalyzer, AccessAnalyzerFacade),
    'awslambda': Classes(Lambdas, LambdaFacade),
    'cloudformation': Classes(CloudFormation, CloudFormationFacade),
    'cloudtrail': Classes(CloudTrail, CloudTrailFacade),
    'cloudwatch': Classes(CloudWatch, CloudWatchFacade),
    'cloudfront': Classes(CloudFront, CloudFrontFacade),
    'codebuild': Classes(CodeBuild, CodeBuildFacade),
    'config': Classes(Config, ConfigFacade),
    'directconnect': Classes(DirectConnect, DirectConnectFacade),
    'dynamodb': Classes(DynamoDB, DynamoDBFacade),
    'ec2': Classes(EC2, EC2Facade, ACCOUNT),
    'efs': Classes(EFS, EFSFacade),
    'elasticache': Classes(ElastiCache, ElastiCacheFacade),
    'elb': Classes(ELB, ELBFacade),
    'elbv2': Classes(ELBv2, ELBv2Facade),
    'emr': Classes(EMR, EMRFacade),
    'iam': Classes(IAM, IAMFacade),
    'kms': Classes(KMS, KMSFacade),
    'rds': Classes(RDS, RDSFacade),
    'redshift': Classes(Redshift, RedshiftFacade),
    'route53': Classes(Route53, Route53Facade),
    's3': Classes(S3, S3Facade),
    'ses': Classes(SES, SESFacade),
    'sns': Classes(SNS, SNSFacade),
    'sqs': Classes(SQS, SQSFacade),
    'vpc': Classes(VPC),
    'secretsmanager': Classes(SecretsManager, SecretsManagerFacade),
    'apigateway': Classes(APIGateway, APIGatewayFacade),
    'opensearch': Classes(OpenSearch, OpenSearchFacade),
    'stepfunctions': Classes(StepFunctions, StepFunctionsFacade),
    'eventbridge': Classes(EventBridge, EventBridgeFacade),
    'kinesis': Classes(Kinesis, KinesisFacade),
    'msk': Classes(MSK, MSKFacade),
    'sagemaker': Classes(SageMaker, SageMakerFacade, ('secret_detector',)),
    'cognito': Classes(CognitoPublic, CognitoPublicFacade),
    'docdb': Classes(DocDBPublic, DocDBPublicFacade),
    'guardduty': Classes(GuardDutyPublic, GuardDutyPublicFacade),
    'ecr': Classes(ECRPublic, ECRPublicFacade, ACCOUNT),
    'ecs': Classes(ECSPublic, ECSPublicFacade, ACCOUNT),
    'eks': Classes(EKSPublic, EKSPublicFacade, ACCOUNT),
    'inspector2': Classes(Inspector2, Inspector2Facade, ACCOUNT),
    'securityhub': Classes(SecurityHubPublic, SecurityHubPublicFacade),
    'wafv2': Classes(WAFv2Public, WAFv2PublicFacade, ACCOUNT),
    'backup': Classes(BackupPublic, BackupPublicFacade, ACCOUNT),
    'bedrock': Classes(BedrockPublic, BedrockFacade),
    'macie': Classes(MaciePublic, MacieFacade),
    'networkfirewall': Classes(NetworkFirewallPublic, NetworkFirewallFacade, ACCOUNT),
    'ssm': Classes(SSMPublic, SSMPublicFacade),
    'identitycenter': Classes(IdentityCenter, IdentityCenterFacade, ACCOUNT),
    'organizations': Classes(Organizations, OrganizationsFacade, ('partition', 'owner_id')),
}
FACADES = {**{name: (classes.facade, classes.needs) for name, classes in CLASSES.items() if classes.facade},
           's3_advanced': (S3AdvancedFacade, ACCOUNT)}  # The second one of S3.
