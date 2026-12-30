"""RDS and Redshift. The names are those of tests/contract/accounts/databases.py."""
from tests.contract.accounts import databases as account  # noqa: F401  Used by the test.
from tests.contract.rule_cases import Case


REFUSED = ('rds', 'redshift')
RDS, REDSHIFT = 'https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/', 'https://docs.aws.amazon.com/redshift/latest/mgmt/'
BACKUPS = RDS + 'USER_WorkingWithAutomatedBackups.BackupRetention.html'


def case(rule, level, insecure, source):
    return Case(rule, rule, level, insecure, source)


CASES = [
    case('rds-instance-backup-disabled', 'danger', {'db-nobackup'}, BACKUPS),
    case('rds-instance-ca-certificate-deprecated', 'warning', {'db-oldca'}, RDS + 'UsingWithRDS.SSL.html'),
    case('rds-instance-no-minor-upgrade', 'danger', {'db-noupgrade'}, RDS + 'USER_UpgradeDBInstance.Upgrading.html'),
    case('rds-instance-publicly-accessible', 'danger', {'db-public'}, RDS + 'USER_VPC.WorkingWithRDSInstanceinaVPC.html'),
    case('rds-instance-short-backup-retention-period', 'warning', {'db-shortbackup'}, BACKUPS),
    case('rds-instance-single-az', 'warning', {'db-onezone'}, RDS + 'Concepts.MultiAZ.html'),
    case('rds-instance-storage-not-encrypted', 'warning', {'db-plain'}, RDS + 'Overview.Encryption.html'),
    case('rds-security-group-allows-all', 'danger', {'group-open'},
         'https://docs.aws.amazon.com/AmazonRDS/latest/APIReference/API_DBSecurityGroup.html'),
    case('rds-snapshot-public', 'danger', {'snap-public', 'csnap-public'}, RDS + 'USER_ShareSnapshot.html'),
    case('redshift-cluster-database-not-encrypted', 'warning', {'cluster-plain'},
         REDSHIFT + 'working-with-db-encryption.html'),
    case('redshift-cluster-no-version-upgrade', 'warning', {'cluster-noupgrade'}, REDSHIFT + 'working-with-clusters.html'),
    case('redshift-cluster-publicly-accessible', 'danger', {'cluster-public'}, REDSHIFT + 'managing-clusters-vpc.html'),
    case('redshift-parameter-group-logging-disabled', 'warning', {'params-nologs'}, REDSHIFT + 'db-auditing.html'),
    case('redshift-parameter-group-ssl-not-required', 'danger', {'params-nossl'}, REDSHIFT + 'connecting-ssl-support.html'),
    case('redshift-security-group-whitelists-all', 'danger', {'group-open'}, REDSHIFT + 'security-network-isolation.html'),
]
