"""What a scan leaves with --engine inherited, the way back: exit code, files, and one digest for each part of the report.

`tests/data/default-output.json` holds the values from before the option existed, when this was the only engine. Since then only
the name of the engine was added to the report. The digests say nothing about whether the output is right; the rule cases in
tests/contract do that. tests/test_engine_option.py compares the default engine with it. When a change of the report is intended:

    python -B -m tests.default_output FOLDER     # write what the digests are made of; compare two commits with a diff tool
    python -B -m tests.default_output --record   # write new values and name the reason in the commit
"""
import functools
import hashlib
import importlib
import inspect
import json
from pathlib import Path
import re
import sys
import tempfile

from ScoutSuite.__main__ import run, run_async
from ScoutSuite.core.cli_parser import ScoutSuiteArgumentParser
from tests.contract import adapter_current as scanner
from tests.contract.accounts import databases, messaging
from tests.contract.aws_account import SyntheticAccount
from tests.contract.faults import with_fault
from tests.contract.other_accounts import azure_storage_account, gcp_bucket


RECORD = Path(__file__).parent / 'data/default-output.json'
TIME = re.compile(r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:?\d\d)?')
GROUPS = ('iam', 'network', 'edge', 's3', 'databases', 'trails', 'messaging')
OTHERS = ('awslambda', 'backup', 'dynamodb', 'ecr', 'ecs', 'eks', 'guardduty', 'opensearch', 'secretsmanager', 'securityhub', 'wafv2')
KEY = re.compile(r'\bk1:[0-9a-f]{32}\b')  # Made from the content of an element, and that can have a time.
PUBLIC = {'rds': {'rds-instance-publicly-accessible': ['rds.regions.eu-west-1.vpcs.vpc-1.instances.db-public']}}


def _group(name, folder):
    module = importlib.import_module('tests.contract.accounts.' + name)
    return scanner.scan_aws(SyntheticAccount(module.bad()), module.SERVICES, folder, **getattr(module, 'OPTIONS', {}))


def _databases(folder, **options):
    return scanner.scan_aws(SyntheticAccount(databases.bad()), databases.SERVICES, folder, **options)


def _excepted(folder):
    exceptions = folder / 'accepted.js'
    exceptions.write_text('exceptions =\n' + json.dumps(PUBLIC), encoding='utf-8')
    return _databases(folder, exceptions=str(exceptions))


def _refused(folder):
    return scanner.scan_aws(with_fault(messaging.bad(), 'sqs:ListQueues', 'denied'), ['sns', 'sqs'], folder)


def _updated(folder):
    _refused(folder)
    return scanner.scan_aws(SyntheticAccount(messaging.bad()), ['ses'], folder, update=True)


def _replayed(folder, result_format):
    _databases(folder, result_format=result_format)
    return scanner.replay(folder, result_format=result_format)


SCANS = {
    **{name: functools.partial(_group, name) for name in GROUPS},
    'empty account': lambda folder: scanner.scan_aws(SyntheticAccount({}), OTHERS, folder),
    'sqlite': lambda folder: _databases(folder, result_format='sqlite'),
    'exceptions': _excepted,
    'refused': _refused,
    'strict': lambda folder: _databases(folder, strict_completeness=True),
    'update': _updated,
    'local': lambda folder: _replayed(folder, 'json'),
    'local sqlite': lambda folder: _replayed(folder, 'sqlite'),
    'local without a report': scanner.replay,
    'azure': lambda folder: scanner.scan_azure_storage(
        [azure_storage_account('plain', https_only=False), azure_storage_account('strict')], folder),
    'azure local': lambda folder: scanner.replay(folder, 'azure'),
    'gcp': lambda folder: scanner.scan_gcp_storage([gcp_bucket('plain', versioning=False), gcp_bucket('kept')], folder),
}


def _masked(text):
    return KEY.sub('k1:<key>', TIME.sub('<time>', text))


def _results(run):
    """{part: text}. The order of keys counts, because the file has to be the same."""
    parts = run.results()
    services = parts.pop('services')
    for service in parts['service_list']:
        data = services.pop(service)
        parts.update({f'services.{service}.{name}': data.pop(name) for name in ('findings', 'filters')})
        parts[f'services.{service}'] = data
    parts['other services'] = services
    issues = (parts.get('collection_status') or {}).get('issues')
    if issues:  # Services are read at the same time, so the order of their gaps differs between two runs.
        issues.sort(key=lambda issue: json.dumps(issue, sort_keys=True))
    return {name: _masked(json.dumps(value, ensure_ascii=False)) for name, value in parts.items()}


def _text(path):
    text = _masked(path.read_text(encoding='utf-8'))
    if path.name.startswith('scoutsuite_errors_'):  # Without lines of the source code and folders of the computer.
        return json.dumps(sorted([error['service'], error['exception']] for error in json.loads(text)))
    if path.name.startswith('scoutsuite_results_'):  # Its parts have a digest each. This is about spaces and line breaks.
        return f'{text[:60]}... {len(text)} characters'
    # The page names its data with the separator of the computer: Windows and Linux differ.
    return text.replace('src="scoutsuite-results\\', 'src="scoutsuite-results/')


def _is_asset(path):
    return path.startswith('inc-')


def output_of(scan, folder):
    """(exit code, names of the files, {part: text}) of one scan. Files that every report brings are left to assets_of()."""
    run = SCANS[scan](folder)
    files = sorted(path.relative_to(folder).as_posix() for path in folder.rglob('*') if path.is_file())
    own = [name for name in files if not _is_asset(name)]
    texts = {name: _text(folder / name) for name in own if not name.endswith('.db')}
    has_results = any('/scoutsuite_results_' in name for name in own)
    return run.exit_code, own, {**texts, **(_results(run) if has_results else {})}


def inherited_output(scan, folder):
    with scanner.chosen('inherited'):
        return output_of(scan, folder)


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def summary_of(scan, folder):
    code, files, parts = inherited_output(scan, folder)
    return {'exit_code': code, 'files': files, 'parts': {name: digest(text) for name, text in parts.items()}}


def assets_of(folder):
    """Pages, scripts and licenses that a report brings, whatever was scanned. Line ends depend on the checkout."""
    files = {path.relative_to(folder).as_posix(): path for path in folder.rglob('*') if path.is_file()}
    return digest('\n'.join(f'{name} {hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()}'
                            for name, path in sorted(files.items()) if _is_asset(name)))


def _options(parser):
    return {f'{" ".join(action.option_strings)} -> {action.dest}, default {action.default!r}, choices {action.choices!r}'
            for action in parser._actions if action.option_strings}


def interfaces():
    """{interface: descriptions}: the options of the command line, and the parameters of the Python functions."""
    providers = {name: _options(parser) for name, parser in ScoutSuiteArgumentParser().subparsers.choices.items()}
    common = set.intersection(*providers.values())
    functions = {function.__name__: {f'{one.name}, default {one.default!r}' if one.default is not one.empty else one.name
                                     for one in inspect.signature(function).parameters.values()} for function in (run, run_async)}
    return {name: sorted(found) for name, found in
            {**functions, 'every provider': common, **{name: found - common for name, found in providers.items()}}.items()}


def _write(folder):
    for scan in SCANS:
        with tempfile.TemporaryDirectory() as temporary:
            _, _, parts = inherited_output(scan, Path(temporary))
        for name, text in parts.items():
            path = folder / scan.replace(' ', '-') / (name.replace('/', '-') + '.txt')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')


def _record():
    found = {'interfaces': interfaces(), 'scans': {}}
    for scan in SCANS:
        with tempfile.TemporaryDirectory() as temporary:
            found['scans'][scan] = summary_of(scan, Path(temporary))
            if scan == GROUPS[0]:
                found['assets'] = assets_of(Path(temporary))
    RECORD.write_text(json.dumps(found, indent=1) + '\n',
                      encoding='utf-8', newline='\n')


if __name__ == '__main__':
    import conftest  # noqa: F401  Its offline guard forbids the network and credentials.
    _record() if sys.argv[1:] == ['--record'] else _write(Path(sys.argv[1]))
