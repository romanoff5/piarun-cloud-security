"""One case for each provider runs from API answers to a saved report, and only the adapter knows the scanner."""
import ast
from pathlib import Path

from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount, days_ago
from tests.contract.other_accounts import azure_storage_account, gcp_bucket
from tests.contract.verdicts import chosen, verdict


HERE = Path(__file__).parent


def assert_flagged(results, rule, bad, good):
    """The rule names the bad resource, and nothing else."""
    found = verdict(results, rule)
    assert found.status == 'flagged'
    assert chosen(found.flagged, [bad]) == ({bad}, 0)
    assert not any(good in names for names in found.flagged)


def test_only_adapters_import_the_scanner():
    def imported(path):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, ast.Import):
                yield from (name.name for name in node.names)
            elif isinstance(node, ast.ImportFrom):
                yield node.module or ''

    users = {path.name for path in HERE.rglob('*.py') if any(name.split('.')[0] == 'ScoutSuite' for name in imported(path))}
    assert users == {'adapter_current.py'}


def test_aws_region_without_encryption_by_default(tmp_path):
    account = SyntheticAccount({
        'ec2:GetEbsEncryptionByDefault': {'EbsEncryptionByDefault': False},
        'ec2:GetEbsDefaultKmsKeyId': {'KmsKeyId': 'alias/aws/ebs'}})
    found = verdict(scanner.scan_aws(account, ['ec2'], tmp_path).results(), 'ec2-ebs-default-encryption-disabled')
    assert (found.status, len(found.flagged)) == ('flagged', 1)


def test_aws_bucket_without_versioning(tmp_path):
    account = SyntheticAccount({
        's3:ListBuckets': {'Buckets': [{'Name': name, 'CreationDate': days_ago(9)} for name in ('plain', 'kept')]},
        's3:GetBucketLocation': {'LocationConstraint': 'eu-west-1'},
        's3:GetBucketVersioning': lambda request: {'Status': 'Enabled'} if request['Bucket'] == 'kept' else {}})
    results = scanner.scan_aws(account, ['s3'], tmp_path).results()
    assert_flagged(results, 's3-bucket-no-versioning', bad='plain', good='kept')


def test_azure_storage_account_that_accepts_plain_http(tmp_path):
    accounts = [azure_storage_account('plain', https_only=False), azure_storage_account('strict')]
    run = scanner.scan_azure_storage(accounts, tmp_path)
    assert run.exit_code == 0
    assert_flagged(run.results(), 'storageaccount-account-allowing-clear-text', bad='plain', good='strict')


def test_google_cloud_bucket_without_versioning(tmp_path):
    run = scanner.scan_gcp_storage([gcp_bucket('plain', versioning=False), gcp_bucket('kept')], tmp_path)
    assert run.exit_code == 0
    assert_flagged(run.results(), 'cloudstorage-bucket-no-versioning', bad='plain', good='kept')
