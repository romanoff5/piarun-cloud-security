"""X-94: a key that AWS owns encrypts too, and then `StorageEncrypted` is false. From the answer of AWS to the finding."""
import pytest

from piarun.model import Outcome
from piarun.providers.aws.resources.rds.instances import RDSInstances
from tests.contract.declared import evaluate, inventory_of, paths, product_reader


RULE = 'rds-instance-storage-not-encrypted'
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


def collected(encrypted, kind):
    answer = {'DBInstanceIdentifier': 'one', 'StorageEncrypted': encrypted, 'StorageEncryptionType': kind}
    parser = RDSInstances.__new__(RDSInstances)
    return parser._parse_instance({name: value for name, value in answer.items() if value is not ABSENT})


def judged(instances):
    """The finding of the rule in the default ruleset."""
    files, reader = product_reader('aws')
    entries = files.read('rulesets/default.json')['rules'][f'{RULE}.json']
    ruleset = reader.read({'rules': {f'{RULE}.json': entries}}, 'x-94')
    assert ruleset.problems == ()
    tree = {'rds': {'regions': {'eu-west-1': {'vpcs': {'vpc-1': {'instances': instances}}}}}}
    return evaluate(ruleset, inventory_of(tree))[RULE]


@pytest.mark.parametrize(('encrypted', 'kind', 'expected'), CASES)
def test_the_kind_of_key_decides_if_rds_reports_no_encryption(encrypted, kind, expected):
    name, instance = collected(encrypted, kind)
    assert instance['StorageEncryptionType'] == (None if kind is ABSENT else kind)
    finding = judged({name: instance})
    assert len(paths(finding, expected)) == 1 and finding.numbers.checked == 1
    assert finding.numbers.flagged == int(expected is Outcome.INSECURE)


def test_a_saved_report_without_the_field_keeps_its_finding():
    assert judged({'one': {'StorageEncrypted': False}}).numbers.flagged == 1
