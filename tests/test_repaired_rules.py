"""Rules whose condition was wrong: X-05, X-09, X-11, X-14 and X-16 of docs/pci/PCI-02/DISAGREEMENTS.md."""
import pytest

from piarun.providers.aws.resources.ec2.security_group_rules import rules_of
from tests.contract.joined_services import ec2, group, regional
from tests.test_ipv6_rules import V4, V6, permission
from tests.test_p6b_danger_rules import evaluate

KNOWN, PLAIN = 'ec2-security-group-opens-known-port-to-all', 'ec2-security-group-opens-plaintext-port'


def answer(rule, services, tmp_path):
    """(flagged items, whether the finding is incomplete) of a rule with one configuration"""
    finding, = evaluate(rule, services, tmp_path).values()
    return finding['flagged_items'], finding.get('assessment_status') == 'incomplete'


def port_findings(rule, tmp_path, *permissions):
    """The names of the known ports that the group opens to everyone."""
    one = {**group('sg-1'), 'rules': {'ingress': rules_of(permissions), 'egress': rules_of([])}}
    found = evaluate(rule, {'ec2': ec2([one])}, tmp_path)
    return {key.split('-opens-')[1].removesuffix('-port-to-all').removeprefix('plaintext-port-')
            for key, finding in found.items() if finding['flagged_items']}


@pytest.mark.parametrize('first,last,expected', [
    (22, 22, {'SSH'}), (22, 80, {'SSH', 'SMTP'}), (20, 22, {'SSH'}), (1, 21, set()), (23, 24, set()), (26, 1432, set()),
    (1433, 1521, {'MsSQL', 'Oracle DB'}), (3000, 6000, {'MySQL', 'RDP', 'PostgreSQL'}), (2, 65535, {
        'SSH', 'SMTP', 'MsSQL', 'Oracle DB', 'NFS', 'MySQL', 'RDP', 'PostgreSQL', 'MongoDB'}), (220, 229, set())])
def test_a_range_opens_every_known_port_in_it(first, last, expected, tmp_path):
    assert port_findings(KNOWN, tmp_path, permission('tcp', V4, first=first, last=last)) == expected
    assert port_findings(KNOWN, tmp_path, permission('tcp', V6, first=first, last=last)) == expected
    assert port_findings(KNOWN, tmp_path, permission('tcp', '10.0.0.0/8', first=first, last=last)) == set()


def test_a_range_counts_only_for_its_own_protocol(tmp_path):
    assert port_findings(KNOWN, tmp_path, permission('udp', V4, first=20, last=60)) == {'DNS'}


@pytest.mark.parametrize('first,last,expected', [
    (21, 21, {'FTP'}), (20, 25, {'FTP', 'Telnet'}), (22, 23, {'Telnet'}), (22, 22, set()), (80, 90, set())])
def test_a_range_opens_ports_for_cleartext(first, last, expected, tmp_path):
    assert port_findings(PLAIN, tmp_path, permission('tcp', '10.0.0.0/8', first=first, last=last)) == expected


@pytest.mark.parametrize('one', [permission('tcp', V4, first=0, last=65535), permission('-1', V4, first=None, last=None)])
def test_all_ports_are_one_finding_and_not_one_for_each_known_port(one, tmp_path):
    assert port_findings(KNOWN, tmp_path, one) == set()
    opened = {**group('sg-1'), 'rules': {'ingress': rules_of([one]), 'egress': rules_of([])}}
    assert answer('ec2-security-group-opens-all-ports-to-all', {'ec2': ec2([opened])}, tmp_path) == (1, False)


@pytest.mark.parametrize('version,expected', [
    ('TLSv1.1_2016', (1, False)), ('TLSv1_2016', (1, False)), ('TLSv1', (1, False)), ('TLSv1.2_2018', (0, False)),
    ('TLSv1.2_2021', (0, False)), ('TLSv1.3_2025', (0, False)), (None, (0, True))])
def test_a_distribution_that_accepts_tls_1_1(version, expected, tmp_path):
    one = {'id': 'E1', 'name': 'E1', 'viewer_certificate': {'MinimumProtocolVersion': version} if version else {}}
    services = {'cloudfront': {'distributions': {'E1': one}, 'distributions_count': 1}}
    assert answer('cloudfront-distribution-insecure-origin', services, tmp_path) == expected


@pytest.mark.parametrize('condition,flagged', [
    (None, 1), ({'Bool': {'aws:SecureTransport': 'true'}}, 1), ({'IpAddress': {'aws:SourceIp': V4}}, 1),
    ({'StringNotEquals': {'aws:SourceVpce': 'vpce-1'}}, 1), ({'StringLike': {'aws:SourceVpce': '*'}}, 1),
    ({'StringEquals': {'aws:SourceVpce': 'vpce-1'}}, 0), ({'StringEquals': {'aws:SourceVpc': ['vpc-1', 'vpc-2']}}, 0),
    ({'IpAddress': {'aws:SourceIp': '192.0.2.0/24'}}, 0), ({'StringEquals': {'aws:PrincipalOrgID': 'o-example'}}, 0)])
def test_a_bucket_for_everyone_or_for_one_network(condition, flagged, tmp_path):
    statement = {'Effect': 'Allow', 'Principal': '*', 'Action': 's3:*', 'Resource': 'arn:aws:s3:::one/*'}
    bucket = {'id': 'one', 'name': 'one', 'policy_collection_status': 'success',
              'policy': {'Statement': [{**statement, 'Condition': condition} if condition else statement]}}
    services = {'s3': {'buckets': {'one': bucket}, 'buckets_count': 1}}
    assert answer('s3-bucket-world-policy-star', services, tmp_path) == (flagged, False)


@pytest.mark.parametrize('users,status,expected', [
    (['arn:user'], 'expired', (1, False)), (['arn:user'], 'expiring_soon', (1, False)), (['arn:user'], 'valid', (0, False)),
    ([], 'expired', (0, False)), (['arn:user'], None, (0, True)), (None, 'valid', (0, True))])
def test_a_certificate_that_nobody_uses_needs_no_renewal(users, status, expected, tmp_path):
    certificate = {'id': 'c', 'name': 'c', 'InUseBy': users, 'expiry_status': status}
    services = {'acm': regional(certificates={'c': certificate})}
    assert answer('acm-certificate-with-close-expiration-date', services, tmp_path) == expected


@pytest.mark.parametrize('actions,enabled,expected', [
    (['arn:topic'], True, (0, False)), (['arn:topic'], False, (1, False)), ([], True, (1, False)), ([], False, (1, False)),
    (['arn:topic'], None, (0, True))])
def test_an_alarm_that_tells_nobody(actions, enabled, expected, tmp_path):
    alarm = {'id': 'a', 'name': 'a', 'AlarmActions': actions, **({} if enabled is None else {'ActionsEnabled': enabled})}
    assert answer('cloudwatch-alarm-without-actions', {'cloudwatch': regional(alarms={'a': alarm})}, tmp_path) == expected
