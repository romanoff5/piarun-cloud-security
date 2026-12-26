"""Signing in to AWS: each source of credentials, what a failure says, and what AWS sees. No real credentials or requests."""
import logging
import re
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

import boto3
from botocore.exceptions import NoCredentialsError, ProfileNotFound
import pytest

from ScoutSuite import __main__ as command_line
from ScoutSuite import __version__
from ScoutSuite.providers.base.authentication_strategy import AuthenticationException
from ScoutSuite.providers.base.authentication_strategy_factory import get_authentication_strategy
from ScoutSuite.utils import get_user_agent
from tests.contract.aws_errors import error

KEYS = {'aws_access_key_id': 'SYNTHETIC-ID', 'aws_secret_access_key': 'SYNTHETIC-SECRET'}
TOKEN = {'aws_session_token': 'SYNTHETIC-TOKEN'}


def sign_in(options, session=None, failure=None):
    """Returns the credentials and the arguments that the SDK got."""
    with patch.object(boto3, 'Session', side_effect=failure, return_value=session or Mock()) as made:
        return get_authentication_strategy('aws').authenticate(**options), made.call_args


@pytest.mark.parametrize('options, expected', [
    ({}, {}), ({'profile': 'demo'}, {'profile_name': 'demo'}), (KEYS, KEYS), ({**KEYS, **TOKEN}, {**KEYS, **TOKEN}),
    ({'profile': 'demo', **KEYS}, {'profile_name': 'demo'}), ({'profile': None, 'tenant_id': 'other provider'}, {}),
    ({**KEYS, 'aws_session_token': ''}, KEYS)],
    ids=['default chain', 'profile', 'keys', 'keys and token', 'profile first', 'options of others', 'empty token'])
def test_each_source_of_credentials(options, expected):
    session = Mock()
    credentials, made = sign_in(options, session)
    assert (made.args, made.kwargs) == ((), expected) and credentials.session is session


def test_aws_is_asked_once_who_signed_in():
    session = Mock()
    sign_in({}, session)
    session.client.assert_called_once_with('sts')
    session.client.return_value.get_caller_identity.assert_called_once_with()


def test_requests_name_the_product():
    credentials, _ = sign_in({})
    inner = credentials.session._session
    assert (inner.user_agent_name, inner.user_agent_version) == ('Piarun Cloud Security', __version__)
    assert inner.user_agent_extra == get_user_agent()


@pytest.mark.parametrize('failure', [ProfileNotFound(profile='demo'), NoCredentialsError()])
def test_a_source_that_does_not_work_says_why(failure):
    with pytest.raises(AuthenticationException, match=re.escape(str(failure))):
        sign_in({'profile': 'demo'}, failure=failure)


@pytest.mark.parametrize('options, missing', [
    (['--access-keys', '--access-key-id', 'SYNTHETIC-ID'], 'secret access key'),
    (['--access-keys', '--secret-access-key', 'SYNTHETIC-SECRET'], 'access key ID'),
    (['--access-key-id', 'SYNTHETIC-ID'], 'secret access key'), (['--session-token', 'SYNTHETIC-TOKEN'], 'access key ID')])
def test_half_of_a_key_ends_the_scan_and_uses_no_other_account(options, missing, capsys, caplog):
    """X-44: the default credentials of the computer can belong to another account."""
    with patch.object(sys, 'argv', ['scout', 'aws', '--no-browser', *options]), patch.object(boto3, 'Session') as made:
        assert command_line.run_from_cli() == 101
    made.assert_not_called()
    shown = capsys.readouterr()
    said = shown.out + shown.err + caplog.text
    assert missing in said and 'SYNTHETIC' not in said


def test_refused_credentials_are_no_sign_in_and_stay_secret(caplog):
    session = Mock()
    session.client.return_value.get_caller_identity.side_effect = error('InvalidClientTokenId', 403)
    with caplog.at_level(logging.DEBUG), pytest.raises(AuthenticationException, match='InvalidClientTokenId') as refused:
        sign_in({**KEYS, **TOKEN}, session)
    said = str(refused.value) + repr(refused.value) + caplog.text
    assert not [value for value in {**KEYS, **TOKEN}.values() if value in said]


def test_the_libraries_only_report_errors():
    names = ('botocore', 'botocore.auth', 'urllib3')
    before = {name: logging.getLogger(name).level for name in names}
    try:
        for name in names:
            logging.getLogger(name).setLevel(logging.DEBUG)
        sign_in({})
        assert {logging.getLogger(name).level for name in names} == {logging.ERROR}
    finally:
        for name, level in before.items():
            logging.getLogger(name).setLevel(level)


def test_the_credentials_do_not_show_their_values():
    session = SimpleNamespace(client=lambda _: Mock(), _session=Mock())
    credentials, _ = sign_in(KEYS, session)
    assert KEYS['aws_secret_access_key'] not in repr(credentials) + str(vars(credentials))
