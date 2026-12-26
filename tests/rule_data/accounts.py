"""Collected data of synthetic accounts, as a scan leaves it: careful, everything wrong and without access.

Each one is judged again with missing values and in turned order. A scan runs once.
"""
import functools
import importlib
from pathlib import Path
import tempfile

from ScoutSuite.bridge.gaps import OF_RULES as REASONS_OF_RULES
from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount
from tests.contract.other_accounts import azure_storage_account, gcp_bucket
from tests.contract.rule_cases import RefusingAccount


GROUPS = ('iam', 'network', 'edge', 's3', 'databases', 'trails', 'messaging')
SHARES = 2  # Missing values: every value is left out in one of so many copies.
OF_RULES = ('findings', 'filters')


def _aws(name, kind):
    group = importlib.import_module('tests.contract.cases.' + name)
    account = RefusingAccount(group.REFUSED) if kind == 'refused' else SyntheticAccount(getattr(group.account, kind)())
    return lambda folder: scanner.scan_aws(account, group.account.SERVICES, folder, **getattr(group.account, 'OPTIONS', {}))


SCANS = {
    'aws': {f'{name}-{kind}': functools.partial(_aws, name, kind) for name in GROUPS for kind in ('good', 'bad', 'refused')},
    'azure': {'storage': lambda: functools.partial(scanner.scan_azure_storage, [
        azure_storage_account('plain', https_only=False), azure_storage_account('strict')])},
    'gcp': {'storage': lambda: functools.partial(scanner.scan_gcp_storage, [
        gcp_bucket('plain', versioning=False), gcp_bucket('kept')])}}


def collected(provider, name):
    """(services without findings, gaps of the collection) of a synthetic scan."""
    with tempfile.TemporaryDirectory() as folder:
        results = SCANS[provider][name]()(Path(folder)).results()
    services = {service: {field: value for field, value in results['services'][service].items() if field not in OF_RULES}
                for service in results['service_list']}
    return services, [issue for issue in results['collection_status'].get('issues') or []
                      if issue['reason_code'] not in REASONS_OF_RULES]


def turned(value):
    """The same data with every object and list in the opposite order."""
    if isinstance(value, dict):
        return {name: turned(value[name]) for name in reversed(value)}
    return [turned(element) for element in reversed(value)] if isinstance(value, list) else value


def with_missing_values(value, share, path=()):
    """A copy without some of the values that are neither an object nor a list. The path decides which."""
    if isinstance(value, list):
        return [with_missing_values(element, share, (*path, str(number))) for number, element in enumerate(value)]
    if not isinstance(value, dict):
        return value
    return {name: with_missing_values(element, share, (*path, name)) for name, element in value.items()
            if isinstance(element, (dict, list)) or sum(map(ord, '.'.join((*path, name)))) % SHARES != share}


def variants(services):
    """{name: services}"""
    return {'as collected': services, 'turned order': turned(services),
            **{f'missing values {share + 1}': with_missing_values(services, share) for share in range(SHARES)}}
