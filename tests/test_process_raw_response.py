"""The response helper parses pasted SDK output as data and never evaluates it."""

import pytest

from tools.process_raw_response import parse_literal


def test_response_with_timestamps_is_parsed():
    value = "{'Name': 'demo', 'Created': datetime.datetime(2026, 11, 2, 8, 30), 'Tags': [{'Key': 'a'}]}"
    assert parse_literal(value) == {'Name': 'demo', 'Created': None, 'Tags': [{'Key': 'a'}]}


@pytest.mark.parametrize('value', [
    "{'Name': __import__('os').getcwd()}",
    "{'Name': datetime.datetime.now()}",
    "{'Name': datetime.datetime(2026, 1, int('1'))}",
    "[value for value in ()]",
])
def test_code_in_a_response_is_rejected(value):
    with pytest.raises((ValueError, SyntaxError)):
        parse_literal(value)
