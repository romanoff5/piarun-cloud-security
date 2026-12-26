"""How the text of user data is found, whatever way it is encoded, and what the report says if it is not readable."""
import base64
import gzip

import pytest

from piarun.providers.aws.facade.user_data_text import SIZE_LIMIT
from tests.contract.accounts.ec2_api import instance
from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.network_collection import collect, vpc


def facts_of(content):
    """(what the report says about user data with these bytes, or with this text of AWS; messages). It leaves no gap."""
    value = content if isinstance(content, str) else base64.b64encode(content).decode()
    service, gaps, account = collect('ec2', {
        'ec2:DescribeVpcs': {'Vpcs': [vpc('vpc-1')]},
        'ec2:DescribeInstances': {'Reservations': [
            {'ReservationId': 'r-1', 'OwnerId': ACCOUNT, 'Groups': [], 'Instances': [instance('i-1')]}]},
        'ec2:DescribeInstanceAttribute': {'InstanceId': 'i-1', 'UserData': {'Value': value}}})
    assert gaps == []
    found = service['regions'][REGION]['vpcs']['vpc-1']['instances']['i-1']
    return tuple(found['user_data_' + name] for name in ('status', 'format', 'size_bytes', 'secret_status')), account.messages


def unpadded(content):
    return base64.b64encode(content).decode().rstrip('=')


SCRIPT = b'#!/bin/sh\necho ok\n'
LONG = b'#!/bin/sh\n' + b'echo ok\n' * 20 + b'password=x\n'
SECRET = b'#cloud-config\npassword=x'
COMPRESSED = gzip.compress(SECRET, mtime=0)
AS_SCRIPT, AS_SECRET = ('present', 'shell-script', 18, 'none'), ('present', 'cloud-config', 24, 'detected')


@pytest.mark.parametrize('content, facts', [
    (SCRIPT, AS_SCRIPT), (COMPRESSED, AS_SECRET), (b'caf\xe9 au lait', ('present', 'other', 13, 'none')),
    (COMPRESSED + b'rest', AS_SECRET),
    (unpadded(b'#!/bin/sh'), ('present', 'shell-script', 9, 'none')), (unpadded(b'plain'), ('present', 'other', 5, 'none')),
    (unpadded(b'plain') + '\n', ('present', 'other', 5, 'none'))],
    ids=['text', 'compressed', 'not UTF-8', 'bytes after it', 'no padding needed', 'no padding', 'no padding, line break'])
def test_texts_that_are_encoded_once(content, facts):
    assert facts_of(content) == (facts, 0)


@pytest.mark.parametrize('content, facts', [
    (base64.b64encode(SCRIPT), AS_SCRIPT), (base64.b64encode(COMPRESSED), AS_SECRET),
    (base64.encodebytes(LONG), ('present', 'shell-script', len(LONG), 'detected')),
    (base64.b64encode(b'caf\xe9 au lait'), ('present', 'other', 13, 'none')),
    (gzip.compress(base64.b64encode(SECRET), mtime=0), AS_SECRET)],
    ids=['text', 'compressed', 'with line breaks', 'not UTF-8', 'encoded, then compressed'])
def test_texts_that_are_encoded_twice(content, facts):
    """X-56."""
    assert facts_of(content) == (facts, 0)


@pytest.mark.parametrize('text', [b'password', b'echo', b'reboot12', b'echo\nls\n'])
def test_a_text_that_is_base64_by_chance_stays_as_it_is(text):
    """X-56: decoded again, it would be nonsense."""
    assert facts_of(text) == (('present', 'other', len(text), 'none'), 0)


def test_every_compressed_stream_counts():
    """X-56."""
    both = gzip.compress(SCRIPT, mtime=0) + gzip.compress(b'password=x', mtime=0)
    assert facts_of(both) == (('present', 'shell-script', 28, 'detected'), 0)
    assert facts_of(both + b'\0\0rest') == (('present', 'shell-script', 28, 'detected'), 0)


@pytest.mark.parametrize('content', [
    b'\x7fELF\x02\x01\x01\x00\xff\xfe', 'echo ok'.encode('utf-16')])
def test_content_that_is_no_text_is_not_free_of_secrets(content):
    """X-56."""
    assert facts_of(content) == (('undecodable', None, None, 'unknown'), 0)


def test_a_script_before_content_that_is_no_text_is_still_searched():
    """Installers that carry their payload look like this."""
    found, messages = facts_of(b'#!/bin/sh\npassword=x\nexit\n\x00\x01\xff\xfe')
    assert found == ('undecodable', None, None, 'detected') and messages == 0


def test_a_later_stream_that_is_broken_is_not_free_of_secrets():
    found, messages = facts_of(gzip.compress(SCRIPT, mtime=0) + b'\x1f\x8bbroken')
    assert found == ('undecodable', None, None, 'unknown') and messages == 0


def test_content_that_is_made_to_fill_the_memory():
    """Whoever may start an instance chooses it. AWS takes 16 KiB, which can hold much more."""
    found, messages = facts_of(gzip.compress(b' ' * (SIZE_LIMIT + 1), mtime=0))
    assert found == ('undecodable', None, None, 'unknown') and messages == 1


def test_a_broken_stream_cannot_be_decoded():
    found, messages = facts_of(b'\x1f\x8bbroken')
    assert found == ('undecodable', None, None, 'unknown') and messages == 1
