"""The advisory gate must fail closed. OSV responses are synthetic; no network is used."""

import datetime

import pytest

from tools.check_advisories import collect_packages, evaluate, find_advisories


TODAY = datetime.date(2026, 12, 24)
PACKAGE = ('PyPI', 'demo', '1.0')


def exception(**changes):
    return dict({'ecosystem': 'PyPI', 'package': 'demo', 'id': 'CVE-1', 'reason': 'r', 'expires': '2027-01-31'}, **changes)


def test_every_shipped_ecosystem_is_checked():
    packages = collect_packages()
    names = {(ecosystem, name) for ecosystem, name, _ in packages}
    assert {('npm', 'handlebars'), ('npm', 'jquery'), ('npm', 'bootstrap')} <= names
    assert {('PyPI', 'boto3'), ('PyPI', 'azure-identity'), ('PyPI', 'setuptools'), ('PyPI', 'pytest')} <= names


def test_all_result_pages_are_read_and_withdrawn_advisories_ignored():
    calls = []

    def fetch(path, payload=None):
        calls.append((path, payload))
        if path == 'querybatch':
            if payload['queries'][0].get('page_token'):
                return {'results': [{'vulns': [{'id': 'B'}, {'id': 'W'}]}]}
            return {'results': [{'vulns': [{'id': 'A'}], 'next_page_token': 'next'}]}
        return {'vulns/A': {'aliases': ['CVE-1']}, 'vulns/B': {}, 'vulns/W': {'withdrawn': '2026-01-01'}}[path]

    assert find_advisories([PACKAGE], fetch) == {PACKAGE: {'A': {'A', 'CVE-1'}, 'B': {'B'}}}
    assert calls[1][1]['queries'][0]['page_token'] == 'next'


def test_truncated_response_fails():
    with pytest.raises(RuntimeError, match='Incomplete advisory response'):
        find_advisories([PACKAGE], lambda path, payload=None: {'results': []})


def test_unaccepted_advisory_fails_and_alias_exception_is_accepted():
    found = {PACKAGE: {'GHSA-1': {'GHSA-1', 'CVE-1'}}}
    assert evaluate(found, [], TODAY) == ['PyPI demo 1.0: CVE-1, GHSA-1']
    assert evaluate(found, [exception()], TODAY) == []


@pytest.mark.parametrize('changes,message', [
    ({'expires': '2026-12-23'}, 'Expired exception'),
    ({'reason': ''}, 'without a reason'),
    ({'id': 'CVE-2'}, 'Unused exception'),
    ({'package': 'other'}, 'Unused exception'),
])
def test_invalid_exceptions_fail(changes, message):
    problems = evaluate({PACKAGE: {'GHSA-1': {'GHSA-1', 'CVE-1'}}}, [exception(**changes)], TODAY)
    assert any(message in problem for problem in problems)
