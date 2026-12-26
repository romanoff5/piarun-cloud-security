"""What collection delivers for a generated account: resources, gaps, requests, and pages that nobody reads.

`tests/data/collection/SERVICE.json` holds the values from before PCI-05 replaced a collector. They say what is, not what is
right. When a change is intended:

    python -B -m tests.collection.record FOLDER [SERVICE ...]     # write what a scan delivers now, to compare it
    python -B -m tests.collection.record --record [SERVICE ...]   # write new values and name the reason in the commit

A new version of the SDK knows more fields. Compare the collector with the old version first, then record with the new one.
"""
import functools
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import botocore

from tests.collection.account import GeneratedAccount
from tests.contract import adapter_current as scanner
from tests.contract.aws_errors import denied


RECORDS = Path(__file__).parents[1] / 'data/collection'
SERVICES = ('acm', 'awslambda', 'cloudformation', 'cloudfront', 'cloudtrail', 'cloudwatch', 'codebuild', 'config',
            'directconnect',
            'dynamodb', 'ec2', 'efs', 'elasticache', 'elb', 'elbv2', 'emr', 'iam', 'kms', 'rds', 'redshift', 'route53', 's3',
            'secretsmanager', 'ses', 'sns', 'sqs', 'vpc')  # Those of tickets 25 to 29.
TOGETHER = 'together'
OPTIONS = {'route53': {'regions': ['us-east-1']}}  # The only Region with an API for domains.
ONE_RULE = json.dumps({'about': 'One rule', 'rules': {'iam-user-without-mfa.json': [{'enabled': True, 'level': 'danger'}]}})
NOT_COLLECTED = ('findings', 'filters')
COUNTED_FROM_TODAY = ('days_until_expiry',)


def text_of(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def digest(value):
    return hashlib.sha256(text_of(value).encode()).hexdigest()[:16]


def steady(node):
    """The same tree on every day."""
    if isinstance(node, list):
        return [steady(value) for value in node]
    if isinstance(node, dict):
        return {name: type(value).__name__ if name in COUNTED_FROM_TODAY else steady(value) for name, value in node.items()}
    return node


def gaps(results):
    """Gaps of the collection. Those of rules that lack data come from the rules and not from here."""
    issues = (results.get('collection_status') or {}).get('issues') or []
    found = [[issue.get(name) for name in ('scope', 'status', 'reason_code', 'region')] for issue in issues]
    return sorted((gap for gap in found if not str(gap[2]).startswith('Rule')), key=text_of)


def scan(services, account):
    """(exit code, {service: resources}, gaps)"""
    options = OPTIONS.get(services[0], {}) if len(services) == 1 else {}
    with tempfile.TemporaryDirectory() as folder:
        ruleset = Path(folder) / 'one-rule.json'  # Rules do not change what was collected, and reading all takes long.
        ruleset.write_text(ONE_RULE, encoding='utf-8')
        run = scanner.scan_aws(account, services, Path(folder), ruleset=str(ruleset), **options)
        if not run.results_file():
            return run.exit_code, {}, []
        results = run.results()
    inventory = {service: {name: steady(value) for name, value in results['services'][service].items()
                           if name not in NOT_COLLECTED} for service in services}
    return run.exit_code, inventory, gaps(results)


def refusals(service, operations):
    """{operation: what is left if AWS refuses it}. The resources are a digest: the gap is what matters here."""
    left = {}
    for operation in operations:
        code, inventory, found = scan([service], GeneratedAccount(refused={operation: denied()}))
        left[operation] = {'exit_code': code, 'gaps': found, 'resources': digest(inventory)}
    return left


def whole(service):
    """The record of an account with everything, without the scans that lack something."""
    account = GeneratedAccount()
    code, inventory, found = scan([service], account)
    return {'exit_code': code, 'gaps': found, 'requests': dict(sorted(account.requests.items())),
            'second_page_not_read': account.unread(), 'resources': inventory[service]}


def sparse(service):
    account = GeneratedAccount(sparse=True)
    code, inventory, found = scan([service], account)
    return {'exit_code': code, 'gaps': found, 'resources': inventory.get(service)}


def interrupted(service):
    """AWS limits the requests, and every second page is missing."""
    code, inventory, found = scan([service], GeneratedAccount(second_page_throttled=True))
    return {'exit_code': code, 'gaps': found, 'resources': digest(inventory)}


def together(resources_of=digest):
    """All services in one scan, where data of several services is joined."""
    account = GeneratedAccount()
    code, inventory, found = scan(list(SERVICES), account)
    return {'sdk': botocore.__version__, 'exit_code': code, 'gaps': found, 'requests': dict(sorted(account.requests.items())),
            'resources': {service: resources_of(resources) for service, resources in inventory.items()}}


def record(service):
    if service == TOGETHER:
        return together()
    values = whole(service)
    operations = [name for name in values['requests'] if name != 'sts:GetCallerIdentity']
    return {**values, 'necessary_fields_only': sparse(service), 'second_page_throttled': interrupted(service),
            'refused': refusals(service, operations)}


@functools.cache
def recorded(service):
    return json.loads((RECORDS / f'{service}.json').read_text(encoding='utf-8'))


def differences(old, new, path=''):
    """Where two records differ, as text."""
    if isinstance(old, dict) and isinstance(new, dict):
        yield from (f'{path}.{name} is missing' for name in sorted({*old} - {*new}))
        yield from (f'{path}.{name} is new' for name in sorted({*new} - {*old}))
        pairs = [(f'{path}.{name}', old[name], new[name]) for name in sorted({*old} & {*new})]
    elif isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        pairs = [(f'{path}[{number}]', *pair) for number, pair in enumerate(zip(old, new))]
    else:
        pairs = []
        if old != new:
            yield f'{path}: {text_of(old)[:200]} became {text_of(new)[:200]}'
    for place, before, after in pairs:
        yield from differences(before, after, place)


def write(service, folder):
    folder.mkdir(parents=True, exist_ok=True)
    complete = service == TOGETHER and folder != RECORDS  # For a comparison with a diff tool, every value counts.
    found = together(lambda resources: resources) if complete else record(service)
    text = json.dumps(found, sort_keys=True, ensure_ascii=False, indent=1) + '\n'
    (folder / f'{service}.json').write_text(text, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    target = RECORDS if sys.argv[1] == '--record' else Path(sys.argv[1])
    for wanted in sys.argv[2:] or (*SERVICES, TOGETHER):
        write(wanted, target)
