"""Contract v1: the shared files are the same in both products, and everything that the contract forbids is refused."""
import copy
import hashlib
import json

import pytest

from piarun.report.security_report import ContractError, from_bytes, from_file
from piarun.report.security_report import json_schema, semantics, submission
from piarun.report.security_report.identity import external_id
from tests.contract.security_report_data import CONTRACT, EXAMPLE, SCHEMA, as_bytes, example


# The files that both products agreed on. A new value here needs the agreement of both owners.
AGREED = {'contract-v1.md': '74df70a367f9f622dc0abc08eeba86aad08ec7e3c693f94ae01919d6b7a66833',
          'schema-v1.json': '90ba0f408dcedfca7fd4f606a43819ddac0b67d3bad5ebc76782f56fdcb85aae',
          'example-v1.json': 'fbb78d65b48bfc79bf8f2225bf9eb997f6f8ee2184e7e2b1631b9664f1a0b5fe'}
NUL, KEY = '\0', '-----BEGIN PRIVATE KEY-----\nc3ludGhldGlj\n-----END PRIVATE KEY-----'


def changed(path, value):
    document = example()
    node = document
    for name in path[:-1]:
        node = node[name]
    if value is KeyError:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return document


def refused(document):
    with pytest.raises(ContractError) as error:
        from_bytes(as_bytes(document))
    return error.value.where


def test_the_shared_files_are_the_agreed_ones():
    for name, digest in AGREED.items():
        assert hashlib.sha256((CONTRACT / name).read_bytes()).hexdigest() == digest, name
    assert json_schema.SCHEMA_FILE.read_bytes() == SCHEMA.read_bytes()


def test_the_example_is_valid_and_its_bytes_are_kept():
    found = from_file(EXAMPLE)
    assert found.content == EXAMPLE.read_bytes()
    assert found.digest == AGREED['example-v1.json']
    assert found.batch_id == '11111111-1111-4111-8111-111111111111'


def test_identity_vectors():
    """The two of the example, and one with characters outside ASCII that must not be normalized or escaped."""
    for row in example()['findings']:
        assert external_id('aws', 'synthetic-account', row['rule_id']) == row['external_id']
    text = '["gcp","e\u0301-\u00e9","r\\"\u4e2d"]'
    assert external_id('gcp', 'e\u0301-\u00e9', 'r"\u4e2d') == hashlib.sha256(text.encode('utf-8')).hexdigest()


@pytest.mark.parametrize('path, value, where', [
    (('contract_version',), 2, 'contract_version'), (('contract_version',), True, 'contract_version'),
    (('contract_version',), '1', 'contract_version'), (('extra',), 1, 'file'), (('findings',), KeyError, 'file'),
    (('batch_id',), '11111111-1111-1111-8111-111111111111', 'batch_id'),
    (('batch_id',), '11111111-1111-4111-8111-111111111111\n', 'batch_id'),
    (('batch_id',), 'AAAAAAAA-1111-4111-8111-111111111111', 'batch_id'),
    (('scan', 'assessment_id'), 'x', 'scan'), (('scan', 'provider'), 'AWS', 'scan.provider'),
    (('scan', 'provider'), 'aws\n', 'scan.provider'), (('scan', 'account_id'), '', 'scan.account_id'),
    (('scan', 'account_id'), 5, 'scan.account_id'), (('scan', 'scan_id'), 'x' * 201, 'scan.scan_id'),
    (('scan', 'completed_at'), '2026-02-30T00:00:00Z', 'scan.completed_at'),
    (('scan', 'completed_at'), '2026-01-01T24:01:00Z', 'scan.completed_at'),
    (('scan', 'completed_at'), '2026-01-01T00:00:00+00:00', 'scan.completed_at'),
    (('scan', 'completed_at'), '2026-01-01T00:00:00Z\n', 'scan.completed_at'),
    (('scan', 'completed_at'), '', 'scan.completed_at'), (('scan', 'complete'), 0, 'scan.complete'),
    (('scan', 'complete'), True, 'scan.complete'), (('scan', 'gaps'), [], 'scan.gaps'),
    (('scan', 'gaps', 0, 'reason'), 'AccessDenied', 'scan.gaps[0].reason'),
    (('scan', 'gaps', 0, 'region'), '', 'scan.gaps[0].region'), (('scan', 'gaps', 0, 'rule_id'), KeyError, 'scan.gaps[0]'),
    (('scan', 'gaps', 0, 'rule_id'), 'example-danger', 'findings'),
    (('scan', 'excluded', 'secure_count'), -1, 'scan.excluded.secure_count'),
    (('scan', 'excluded', 'secure_count'), 2 ** 31, 'scan.excluded.secure_count'),
    (('scan', 'excluded', 'secure_count'), 1.0, 'scan.excluded.secure_count'),
    (('findings', 0, 'external_id'), '0' * 64, 'findings[0].external_id'),
    (('findings', 0, 'rule_id'), 'example-other', 'findings[0].external_id'),
    (('findings', 0, 'source_level'), 'critical', 'findings[0].source_level'),
    (('findings', 0, 'source_status'), 'secure', 'findings[0].source_status'),
    (('findings', 0, 'source_status'), 'excepted', 'findings[0].source_status'),
    (('findings', 0, 'title'), 'x' * 256, 'findings[0].title'), (('findings', 0, 'title'), None, 'findings[0].title'),
    (('findings', 0, 'impact'), '', 'findings[0].impact'), (('findings', 0, 'impact'), KeyError, 'findings[0]'),
    (('findings', 0, 'description'), 'x' * 32769, 'findings[0].description'),
    (('findings', 0, 'references'), ['http://a.example'], 'findings[0].references[0]'),
    (('findings', 0, 'references'), ['https://a:b@a.example/'], 'findings[0].references'),
    (('findings', 0, 'references'), ['https://a.example/?X-Amz-Signature=abcdef'], 'findings[0].references'),
    (('findings', 0, 'references'), ['https://a.example'] * 51, 'findings[0].references'),
    (('findings', 0, 'resources'), [], 'findings[0].resources'),
    (('findings', 0, 'resources', 0, 'resource_id'), None, 'findings[0].resources[0].resource_id'),
    (('findings', 0, 'resources', 0, 'resource_id'), 'x' * 513, 'findings[0].resources[0].resource_id'),
    (('findings', 0, 'resources', 0, 'observed'), KEY, 'findings[0].resources[0].observed'),
    (('findings', 0, 'resources', 0, 'observed'), 'x' * 16385, 'findings[0].resources[0].observed')],
    ids=lambda value: str(value)[:40])
def test_what_the_contract_forbids(path, value, where):
    assert refused(changed(path, value)) == where


def test_limits_count_characters_and_not_bytes():
    """The longest allowed title of characters with four bytes each."""
    title = '\U0001f512' * 255
    assert from_bytes(as_bytes(changed(('findings', 0, 'title'), title))).findings[0]['title'] == title


def test_doubles_and_totals(monkeypatch):
    document = example()
    document['findings'].append(copy.deepcopy(document['findings'][0]))
    assert refused(document) == 'findings'
    document = example()
    document['findings'][0]['resources'] *= 2
    assert refused(document) == 'findings[0].resources'
    monkeypatch.setattr(semantics, 'MOST_RESOURCES', 1)
    assert refused(example()) == 'findings'


@pytest.mark.parametrize('content', [
    b'', b'{}', b'[]', b'null', b'{"a":NaN}', b'{"a":1e999}', b'\xef\xbb\xbf' + EXAMPLE.read_bytes(), b'{"a":"\xff"}',
    EXAMPLE.read_bytes()[:-3], EXAMPLE.read_bytes() + b'{}', b'[' * 100000,
    EXAMPLE.read_bytes().replace(b'"contract_version": 1,', b'"contract_version": 1, "contract_version": 1,')], ids=len)
def test_files_that_are_no_clean_json(content):
    with pytest.raises(ContractError):
        from_bytes(content)


def test_size_limit(tmp_path, monkeypatch):
    assert submission.LIMITS.size == 26_214_400 and submission.LIMITS.depth == 32
    path = tmp_path / 'padded.json'
    path.write_bytes(EXAMPLE.read_bytes().ljust(submission.LIMITS.size, b' '))
    assert len(from_file(path).content) == submission.LIMITS.size
    path.write_bytes(EXAMPLE.read_bytes().ljust(submission.LIMITS.size + 1, b' '))
    with pytest.raises(ContractError, match='larger than 26214400 bytes'):
        from_file(path)
    with pytest.raises(ContractError):
        from_file(tmp_path)


def test_messages_never_repeat_what_is_in_the_file():
    secret = 'synthetic-hidden-value'
    for path in (('batch_id',), ('scan', 'provider'), ('findings', 0, 'external_id'), ('scan', secret),
                 ('scan', 'completed_at')):
        with pytest.raises(ContractError) as error:
            from_bytes(as_bytes(changed(path, secret)))
        assert secret not in str(error.value)


def test_an_unknown_word_of_the_schema_is_an_error():
    with pytest.raises(ValueError, match='uniqueItems is not supported'):
        json_schema.check([], {'type': 'array', 'uniqueItems': True}, '')
    assert json.loads(SCHEMA.read_text(encoding='utf-8')) == json_schema.schema_v1()
