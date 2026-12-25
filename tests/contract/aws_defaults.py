"""What AWS answers for a new account: settings with their documented defaults, and errors for settings that do not exist.

Sources: the API references of the services, https://docs.aws.amazon.com/index.html, one page for each operation.
"""
from botocore.session import Session

from tests.contract.aws_errors import error


EC2 = {
    'ec2:DescribeRegions': {'Regions': [  # The account uses one Region, which keeps a scan of all Regions short.
        {'RegionName': name, 'OptInStatus': 'not-opted-in'} for name in Session().get_available_regions('ec2')
        if name != 'eu-west-1']},
    'ec2:GetEbsEncryptionByDefault': {'EbsEncryptionByDefault': False},
    'ec2:GetEbsDefaultKmsKeyId': {'KmsKeyId': 'alias/aws/ebs'},
    'ec2:GetInstanceMetadataDefaults': {'AccountLevel': {}},
    'ec2:GetSnapshotBlockPublicAccessState': {'State': 'unblocked'},
    'ec2:GetImageBlockPublicAccessState': {'ImageBlockPublicAccessState': 'unblocked'},
    'ec2:GetSerialConsoleAccessStatus': {'SerialConsoleAccessEnabled': False},
}
S3 = {
    's3:GetBucketLocation': {'LocationConstraint': 'eu-west-1'},
    's3:GetBucketPolicy': error('NoSuchBucketPolicy', 404),
    's3:GetBucketPolicyStatus': error('NoSuchBucketPolicy', 404),
    's3:GetPublicAccessBlock': error('NoSuchPublicAccessBlockConfiguration', 404),
    's3control:GetPublicAccessBlock': error('NoSuchPublicAccessBlockConfiguration', 404),
    's3:GetBucketWebsite': error('NoSuchWebsiteConfiguration', 404),
    's3:GetBucketLifecycleConfiguration': error('NoSuchLifecycleConfiguration', 404),
    's3:GetBucketReplication': error('ReplicationConfigurationNotFoundError', 404),
    's3:GetBucketCors': error('NoSuchCORSConfiguration', 404),
    's3:GetObjectLockConfiguration': error('ObjectLockConfigurationNotFoundError', 404),
    's3:GetBucketOwnershipControls': {'OwnershipControls': {'Rules': [{'ObjectOwnership': 'BucketOwnerEnforced'}]}},
    's3:GetBucketTagging': error('NoSuchTagSet', 404),
    's3:GetBucketAcl': {'Owner': {'ID': 'owner'}, 'Grants': [
        {'Grantee': {'Type': 'CanonicalUser', 'ID': 'owner'}, 'Permission': 'FULL_CONTROL'}]},
    's3:GetBucketEncryption': {'ServerSideEncryptionConfiguration': {'Rules': [
        {'ApplyServerSideEncryptionByDefault': {'SSEAlgorithm': 'AES256'}, 'BucketKeyEnabled': False}]}},
}
IAM = {
    'iam:GetAccountPasswordPolicy': error('NoSuchEntity', 404),
    'iam:GenerateCredentialReport': {'State': 'COMPLETE'},
    'iam:GetLoginProfile': error('NoSuchEntity', 404),
    'accessanalyzer:ValidatePolicy': {'findings': []},
    'account:GetAlternateContact': error('ResourceNotFoundException', 404),
}
DEFAULTS = {**EC2, **S3, **IAM}
