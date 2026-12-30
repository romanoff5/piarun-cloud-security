"""X-93 and X-94: two rules for RDS instances, from the answer of AWS to the finding.

A key that AWS owns encrypts too, and then `StorageEncrypted` is false. Minor upgrades matter for every engine.
"""
import pytest

from piarun.model import Outcome
from piarun.providers.aws.resources.rds.instances import RDSInstances
from tests.contract.declared import evaluate, inventory_of, paths, product_reader


ENCRYPTION, UPGRADES = 'rds-instance-storage-not-encrypted', 'rds-instance-no-minor-upgrade'
ABSENT = object()
CASES = (
    (True, 'sse-kms', Outcome.SECURE),
    (True, ABSENT, Outcome.SECURE),
    (False, 'sse-rds', Outcome.SECURE),
    (False, 'none', Outcome.INSECURE),
    (False, ABSENT, Outcome.INSECURE),  # An older SDK does not know the field, and the finding must stay.
    (ABSENT, 'none', Outcome.UNKNOWN),
    (ABSENT, ABSENT, Outcome.UNKNOWN),
)


def collected(**answer):
    answer['DBInstanceIdentifier'] = 'one'
    parser = RDSInstances.__new__(RDSInstances)
    return parser._parse_instance({name: value for name, value in answer.items() if value is not ABSENT})


def judged(rule, instances):
    """The finding of the rule in the default ruleset."""
    files, reader = product_reader('aws')
    entries = files.read('rulesets/default.json')['rules'][f'{rule}.json']
    ruleset = reader.read({'rules': {f'{rule}.json': entries}}, 'repairs')
    assert ruleset.problems == ()
    tree = {'rds': {'regions': {'eu-west-1': {'vpcs': {'vpc-1': {'instances': instances}}}}}}
    return evaluate(ruleset, inventory_of(tree))[rule]


@pytest.mark.parametrize(('encrypted', 'kind', 'expected'), CASES)
def test_the_kind_of_key_decides_if_rds_reports_no_encryption(encrypted, kind, expected):
    name, instance = collected(StorageEncrypted=encrypted, StorageEncryptionType=kind)
    assert instance['StorageEncryptionType'] == (None if kind is ABSENT else kind)
    finding = judged(ENCRYPTION, {name: instance})
    assert len(paths(finding, expected)) == 1 and finding.numbers.checked == 1
    assert finding.numbers.flagged == int(expected is Outcome.INSECURE)


def test_a_saved_report_without_the_field_keeps_its_finding():
    assert judged(ENCRYPTION, {'one': {'StorageEncrypted': False}}).numbers.flagged == 1


@pytest.mark.parametrize('engine', ['sqlserver-se', 'sqlserver-ee', 'postgres', ABSENT],
                         ids=['standard', 'enterprise', 'postgres', 'absent'])
@pytest.mark.parametrize(('setting', 'expected'), [
    (False, Outcome.INSECURE), (True, Outcome.SECURE), (ABSENT, Outcome.UNKNOWN)], ids=['off', 'on', 'absent'])
def test_every_engine_needs_minor_upgrades(engine, setting, expected):
    name, instance = collected(Engine=engine, AutoMinorVersionUpgrade=setting)
    finding = judged(UPGRADES, {name: instance})
    assert len(paths(finding, expected)) == 1 and finding.numbers.checked == 1 and finding.level.value == 'danger'
