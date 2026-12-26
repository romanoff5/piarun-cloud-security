#!/usr/bin/env python3
"""Keep the least-privilege AWS policy in step with the SDK calls the collectors make.

The AWS provider source is parsed (never imported or run) and every SDK operation it names
is looked up in ``policy_actions.json``, which records the IAM actions and access level
of each operation. ``--check`` (the default) fails when a call has no entry, an entry has no
call, or the published policy is stale; ``--write`` regenerates the policy files.

Offline: it reads this checkout and botocore's bundled service models only.
"""

import argparse
import ast
import functools
import json
import sys
from pathlib import Path

import botocore.session
from botocore import xform_name

ROOT = Path(__file__).resolve().parents[1]
PROVIDER, SHARED = ROOT / 'ScoutSuite/providers/aws', ROOT / 'piarun/providers/aws'  # The collectors, and what they share.
ACTIONS = SHARED / 'policy_actions.json'
POLICY_DIR = ROOT / 'docs/aws-policy'
POLICY_NAME = 'scoutsuite-read-only-{}.json'
# IAM limit for one customer managed policy, counted without whitespace.
POLICY_LIMIT = 6144

# Files whose client is created from a variable or passed in, so its service is not a literal.
FILE_SERVICES = {
    'facade/cloudwatch.py': ('cloudwatch', 'logs'), 'facade/elbv2_details.py': ('ec2', 'elbv2', 'wafv2'),
    'facade/iam_inline.py': ('iam',), 'facade/inspector2_organization.py': ('inspector2',),
    'facade/secretsmanager.py': ('secretsmanager',), 'facade/ec2_user_data.py': ('ec2',),
    'facade/wafv2_associations.py': ('cloudfront', 'wafv2'),
}
# Generic callers: these get the operation from the collectors, preflight.py from the catalogue itself.
PLUMBING = {'facade/utils.py', 'clients.py', 'pages.py', 'preflight.py'}
# Operations whose method name is assembled at run time.
DYNAMIC = {
    'facade/iam_inline.py': tuple('iam:' + name for name in (
        'GetGroupPolicy', 'GetRolePolicy', 'GetUserPolicy',
        'ListGroupPolicies', 'ListRolePolicies', 'ListUserPolicies')),
}
CLIENT_FACTORIES = {'client', 'get_client', 'get_all_pages', 'get_multiple_entities_from_all_pages'}
# A facade's own helper; it may take the service as an argument or hold it itself.
CLIENT_WRAPPER = '_client'
# Reads that return secret material. None may ever be granted.
SECRET_ACTIONS = {
    'secretsmanager:GetSecretValue', 'secretsmanager:BatchGetSecretValue', 'ssm:GetParameter', 'ssm:GetParameters',
    'ssm:GetParametersByPath', 'ssm:GetParameterHistory', 'kms:Decrypt', 's3:GetObject', 'lambda:GetFunction',
    'ec2:GetPasswordData', 'ec2:GetConsoleOutput', 'ec2:GetConsoleScreenshot', 'dynamodb:GetItem', 'dynamodb:Query',
    'dynamodb:Scan', 'logs:GetLogEvents', 'logs:FilterLogEvents', 'sts:AssumeRole', 'redshift:GetClusterCredentials',
    'athena:GetQueryResults', 'ecr:GetAuthorizationToken', 'acm:ExportCertificate',
}
# API Gateway has one read action for everything, API key values included. Only these paths are granted.
SCOPED_RESOURCES = {
    'apigateway:GET': ['arn:aws:apigateway:*::/' + path for path in (
        'apis', 'apis/*/routes', 'apis/*/stages', 'domainnames', 'restapis', 'restapis/*/resources', 'restapis/*/stages')],
}


@functools.lru_cache(maxsize=None)
def service_models():
    """service name -> {python method name: operation name}"""
    session = botocore.session.get_session()
    return {name: _operations(session, name) for name in session.get_available_services()}


class _operations(dict):
    """Load a service model on first use; most services are never needed."""

    def __init__(self, session, service):
        super().__init__()
        self._load = lambda: session.get_service_model(service)

    def names(self):
        if not self:
            self.update({xform_name(name): name for name in self._load().operation_names})
        return self


def _call_name(node):
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')


def scan_file(path, relative):
    """Return (operations named in the file, reasons the scan is not trustworthy)."""
    models = service_models()
    tree = ast.parse(path.read_text(encoding='utf-8'))
    services, names, client_methods, problems = set(FILE_SERVICES.get(relative, ())), set(), {}, []
    indirect, uses_client, wrapped = [], False, False
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            names.add(node.attr)
            owner = node.value.id if isinstance(node.value, ast.Name) else getattr(node.value, 'attr', '')
            if 'client' in owner.lower():
                client_methods.setdefault(node.attr, node.lineno)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            names.add(node.value)
        elif isinstance(node, ast.Call):
            name = _call_name(node)
            uses_client = uses_client or name in CLIENT_FACTORIES | {CLIENT_WRAPPER}
            if name in CLIENT_FACTORIES | {CLIENT_WRAPPER} and node.args and relative not in PLUMBING:
                service = node.args[0]
                if isinstance(service, ast.Constant) and service.value in models:
                    services.add(service.value)
                    wrapped = wrapped or name == CLIENT_WRAPPER
                elif name != CLIENT_WRAPPER and relative not in FILE_SERVICES:
                    indirect.append(f'{relative}:{node.lineno}: {name}() uses a service that is not a literal')
            if name == 'getattr' and len(node.args) > 1 and isinstance(node.args[1], (ast.BinOp, ast.JoinedStr)) \
                    and relative not in DYNAMIC:
                problems.append(f'{relative}:{node.lineno}: a method name is assembled at run time')
    if not wrapped:
        problems += indirect
    if uses_client and not services and relative not in PLUMBING:
        problems.append(f'{relative}: creates a client for an unknown service')
    operations = set(DYNAMIC.get(relative, ()))
    resolved = set()
    for service in services:
        for method, operation in models[service].names().items():
            if method in names or operation in names:
                operations.add(f'{service}:{operation}')
                resolved.add(method)
    ordinary = {'get_paginator', 'can_paginate', 'close', 'meta', 'exceptions'}
    for method, line in sorted(client_methods.items()):
        if method.split('_')[0] in ('get', 'list', 'describe', 'batch', 'lookup', 'generate', 'create', 'put', 'update',
                                    'delete', 'validate', 'search', 'modify', 'attach', 'detach', 'start', 'stop') \
                and method not in resolved | ordinary and relative not in PLUMBING:
            problems.append(f'{relative}:{line}: client.{method} matches no service used in this file')
    return operations, problems


def scan(*folders):
    """operation -> sorted files that name it, plus every unresolved call."""
    operations, problems = {}, []
    for folder, path in ((folder, path) for folder in folders or (PROVIDER, SHARED) for path in sorted(folder.rglob('*.py'))):
        relative = path.relative_to(folder).as_posix()
        found, issues = scan_file(path, relative)
        problems += issues
        for operation in found:
            operations.setdefault(operation, []).append(relative)
    return operations, problems


def find_drift(operations, catalogue):
    known, ignored = catalogue['operations'], catalogue['not_called']
    problems = [f'{name} is called by {", ".join(files)} but has no entry in {ACTIONS.name}'
                for name, files in sorted(operations.items()) if name not in known and name not in ignored]
    problems += [f'{name} has an entry in {ACTIONS.name} but no collector calls it'
                 for name in sorted(set(known) | set(ignored)) if name not in operations]
    problems += [f'{name} is listed both as called and as not called' for name in sorted(set(known) & set(ignored))]
    return problems


def unsafe_actions(catalogue):
    """Reject anything that is not a List/Read action, or that returns a secret."""
    problems = []
    for name, entry in sorted(catalogue['operations'].items()):
        for action, level in entry.items():
            if level not in ('List', 'Read') or '*' in action:
                problems.append(f'{name}: {action} ({level}) is not a specific read action')
            if action in SECRET_ACTIONS:
                problems.append(f'{name}: {action} returns secret material')
    return problems


def build_policies(catalogue):
    """Policy documents that each fit in one customer managed policy."""
    actions = sorted({action for entry in catalogue['operations'].values() for action in entry})
    documents, current = [], []
    for action in actions:
        if len(_compact(_document(current + [action], len(documents) + 1))) > POLICY_LIMIT:
            documents.append(_document(current, len(documents) + 1))
            current = []
        current.append(action)
    return documents + [_document(current, len(documents) + 1)]


def _document(actions, number):
    general = [action for action in actions if action not in SCOPED_RESOURCES]
    return {'Version': '2012-10-17', 'Statement': [
        {'Sid': f'ScoutSuiteReadOnly{number}', 'Effect': 'Allow', 'Action': general, 'Resource': '*'},
        *[{'Sid': 'ScoutSuite' + ''.join(part.title() for part in action.split(':')), 'Effect': 'Allow',
           'Action': [action], 'Resource': SCOPED_RESOURCES[action]} for action in actions if action in SCOPED_RESOURCES]]}


def _compact(document):
    return json.dumps(document, separators=(',', ':'))


def expected_files(catalogue):
    return {POLICY_NAME.format(number): json.dumps(document, indent=2) + '\n'
            for number, document in enumerate(build_policies(catalogue), 1)}


def check(catalogue, policy_dir=POLICY_DIR):
    operations, problems = scan()
    problems += find_drift(operations, catalogue) + unsafe_actions(catalogue)
    expected = expected_files(catalogue)
    present = {path.name: path.read_text(encoding='utf-8') for path in policy_dir.glob(POLICY_NAME.format('*'))}
    if present != expected:
        problems.append(f'{policy_dir.name}/ is out of date; run tools/aws_minimal_policy.py --write')
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--check', action='store_true', help='verify the policy (default)')
    group.add_argument('--write', action='store_true', help='regenerate the policy files from the catalogue')
    args = parser.parse_args(argv)
    catalogue = json.loads(ACTIONS.read_text(encoding='utf-8'))
    if args.write:
        POLICY_DIR.mkdir(parents=True, exist_ok=True)
        expected = expected_files(catalogue)
        for name, text in expected.items():
            (POLICY_DIR / name).write_text(text, encoding='utf-8', newline='\n')
        stale = {path.name for path in POLICY_DIR.glob(POLICY_NAME.format('*'))} - set(expected)
        if stale:
            print('Remove files that are no longer needed: ' + ', '.join(sorted(stale)), file=sys.stderr)
    problems = check(catalogue)
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        actions = {action for entry in catalogue['operations'].values() for action in entry}
        print(f"AWS policy is current: {len(catalogue['operations'])} operations, {len(actions)} actions, "
              f'{len(expected_files(catalogue))} policies')
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
