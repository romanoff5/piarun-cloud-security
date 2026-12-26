"""Signing in to AWS with a part of a key, errors that quote credentials, and the choice of Regions."""
from unittest.mock import Mock, patch

import boto3
from botocore.exceptions import HTTPClientError
import pytest

from piarun.providers.aws import Product, signed_in_session
from piarun.providers.aws.region_list import selected
from piarun.providers.aws.sign_in import IncompleteKeyError, SignInError
from tests.contract.aws_errors import error as client_error

PRODUCT = Product('product', '1.0', 'details')
KEY_ID, SECRET, TOKEN = 'SYNTHETIC-ID', 'SYNTHETIC-SECRET', 'SYNTHETIC-TOKEN'


def refused(problem, *source):
    """The error of signing in when the question who signed in fails with a problem."""
    session = Mock()
    session.client.return_value.get_caller_identity.side_effect = problem
    with patch.object(boto3, 'Session', return_value=session), pytest.raises(Exception) as caught:
        signed_in_session(PRODUCT, *source)
    return caught.value


@pytest.mark.parametrize('key, missing', [
    ((KEY_ID, None, None), 'secret access key'), ((None, SECRET, None), 'access key ID'),
    ((KEY_ID, '', TOKEN), 'secret access key'), (('', SECRET, TOKEN), 'access key ID'),
    ((None, None, TOKEN), 'access key ID and secret access key'), (('', '', TOKEN), 'access key ID and secret access key')])
def test_a_part_of_a_key_is_an_error_before_any_request(key, missing):
    with patch.object(boto3, 'Session') as made, pytest.raises(IncompleteKeyError) as caught:
        signed_in_session(PRODUCT, None, *key)
    made.assert_not_called()
    assert str(caught.value) == f'Missing: {missing}. The default credentials are not used instead'


@pytest.mark.parametrize('source, expected', [
    (('demo', KEY_ID), {'profile_name': 'demo'}), (('demo', None, SECRET, TOKEN), {'profile_name': 'demo'}),
    (('', '', '', ''), {})])
def test_a_profile_wins_over_a_part_of_a_key_and_nothing_means_the_default_chain(source, expected):
    with patch.object(boto3, 'Session') as made:
        signed_in_session(PRODUCT, *source)
    made.assert_called_once_with(**expected)


def test_the_first_request_already_names_the_product():
    session, seen = Mock(), []
    session.client.side_effect = lambda _: seen.append(session._session.user_agent_name) or Mock()
    with patch.object(boto3, 'Session', return_value=session):
        assert signed_in_session(PRODUCT) is session
    assert seen == ['product']


@pytest.mark.parametrize('token', [TOKEN, TOKEN + '\n', TOKEN + '\nSECOND-LINE'])
def test_given_credentials_are_removed_from_an_error(token):
    header = f'{KEY_ID} {SECRET} {token.encode()!r}'
    found = refused(ValueError('Not a header: ' + header), None, KEY_ID, SECRET, token)
    assert isinstance(found, SignInError) and str(found).startswith('Not a header: *** *** ')
    assert not [value for value in (KEY_ID, SECRET, TOKEN, 'SECOND-LINE') if value in str(found)]
    assert found.__context__ is None and found.__cause__ is None, 'the first error still has the text'


@pytest.mark.parametrize('problem, text', [
    (HTTPClientError(error=ValueError(f"Invalid header value b'{TOKEN}\\n'")), 'Invalid header value ***'),
    (ValueError(f'Header: Credential={KEY_ID}/20260101/r/sts, Signature=0a1b'), 'Header: Credential=*** Signature=***'),
    (ValueError(f'The Canonical String was: x-amz-security-token:{TOKEN} end'), 'was: x-amz-security-token:*** end')])
def test_credentials_of_a_profile_are_removed_from_an_error(problem, text):
    found = refused(problem, 'demo')
    assert isinstance(found, SignInError) and str(found).endswith(text)


def test_an_error_without_credentials_is_not_changed():
    problem = client_error('ExpiredToken')
    assert refused(problem, None, KEY_ID, SECRET, TOKEN) is problem


@pytest.mark.parametrize('chosen, excluded, expected', [
    (None, None, 'abc'), ([], [], 'abc'), (['c', 'a', 'other'], None, 'ac'), (None, ['b'], 'ac'), (['a', 'b'], ['b'], 'a'),
    (['a'], ['a'], '')])
def test_the_regions_that_the_user_wants(chosen, excluded, expected):
    assert selected(['a', 'b', 'c'], chosen, excluded) == list(expected)
