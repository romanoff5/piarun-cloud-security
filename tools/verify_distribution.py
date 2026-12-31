"""Guarded dependency/artifact smoke; run with a clean interpreter outside the checkout."""

import argparse
import contextlib
import hashlib
import importlib
import importlib.metadata
import importlib.util
import io
import json
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace


def check_metadata(dist, source):
    """The package names the Python version, and brings the license, the notices and the dated list of changes."""
    assert dist.metadata['Requires-Python'] == '>=3.11'
    assert dist.metadata['License-Expression'] == 'GPL-2.0-only'
    for name in ('LICENSE', 'NOTICE.md', 'CHANGES.md', 'licenses/Apache-2.0.txt'):
        packaged, = [file for file in dist.files if file.as_posix().endswith('.dist-info/licenses/' + name)]
        assert packaged.locate().read_bytes() == (source / name).read_bytes(), name


def check_files(source, package):
    """The installed package has every file of the source, byte for byte, and no other module. Returns their number."""
    installed = Path(importlib.import_module(package).__file__).resolve().parent
    assert not installed.is_relative_to(source), 'Source checkout shadowed installed artifact'
    extensions = {'.py', '.json', '.html', '.js', '.css', '.zip', '.ico', '.txt'}
    expected = {path.relative_to(source / package) for path in (source / package).rglob('*')
                if path.is_file() and (path.suffix in extensions or path.name in ('.keep', '.gitkeep'))}
    for relative in expected:
        actual, original = installed / relative, source / package / relative
        assert actual.is_file(), f'Missing packaged asset: {package}/{relative}'
        assert hashlib.sha256(actual.read_bytes()).digest() == hashlib.sha256(original.read_bytes()).digest(), relative
    unknown = {path.relative_to(installed) for path in installed.rglob('*.py')} - expected
    assert expected and not unknown, f'Modules that are not in the source: {sorted(map(str, unknown))}'
    return len(expected)


def check_piarun(source):
    """The independent package works from the installed files alone, without the inherited one. Returns the number of files."""
    count = check_files(source, 'piarun')
    for path in sorted((source / 'piarun').rglob('*.py')):
        importlib.import_module('.'.join(path.relative_to(source).with_suffix('').parts).removesuffix('.__init__'))
    assert not [name for name in sys.modules if name.partition('.')[0] == 'ScoutSuite'], 'piarun has loaded ScoutSuite'
    from piarun.contracts import read_javascript, write_javascript
    from piarun.model import Place, Results, Run
    results = Results(Place('aws', '111111111111'), Run('2026-12-26 00:00:00+0000', 'synthetic', 'default'), ('sns',))
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'results.js'
        write_javascript(path, results)
        assert read_javascript(path).results == results
        from piarun.report.security_report import export
        assert export(path, Path(folder) / 'integration.json').submission.findings == []
    return count


def check_bridge(provider, ruleset):
    """The new engine evaluates the installed default ruleset. Nothing was collected, so every finding has to say so."""
    import ScoutSuite
    from ScoutSuite.bridge.run import evaluate
    from ScoutSuite.core.run_context import RunContext
    metadata = Path(ScoutSuite.__file__).parent / 'providers' / provider / 'metadata.json'
    scan = SimpleNamespace(provider_code=provider, account_id='000000000000', services={}, metadata_path=metadata,
                           service_list=sorted({rule.service for rule in ruleset.rules}))
    evaluate(scan, RunContext(provider=provider), ruleset)
    statuses = [finding['assessment_status'] for data in scan.services.values() for finding in data['findings'].values()]
    assert statuses and statuses == ['incomplete'] * len(ruleset.rules), provider


NOTHING = SimpleNamespace(services={}, service_list=[], collection_status={'status': 'partial', 'complete': False, 'issues': []})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--profile', choices=['core', 'aws', 'combined'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    assert not Path.cwd().resolve().is_relative_to(source), 'Run outside the source checkout'
    spec = importlib.util.spec_from_file_location('m01_offline', source / 'tests/offline.py')
    offline = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(offline)
    required = {'core': (), 'aws': ('aws',), 'combined': ('aws', 'azure', 'gcp')}[args.profile]
    guard = offline.OfflineGuard(required_providers=required).install()
    with guard.expect_violation('network'):
        socket.getaddrinfo('offline.invalid', 443)
    import dateutil.parser
    import netaddr
    import cherrypy
    import policyuniverse
    from sqlitedict import SqliteDict
    assert dateutil.parser.parse('2020-01-01').year == 2020
    assert str(netaddr.IPNetwork('192.0.2.0/24')) == '192.0.2.0/24'
    assert cherrypy.__version__
    assert policyuniverse.__file__
    with tempfile.TemporaryDirectory() as temporary:
        with SqliteDict(str(Path(temporary) / 'synthetic.db')) as database:
            database['offline'] = True
            assert database['offline'] is True
    result = {'profile': args.profile, 'python': sys.version.split()[0], 'checks': ['network-denial', 'core-imports']}
    if args.profile != 'combined':
        absent = ['ScoutSuite', 'azure-identity', 'google-auth']
        if args.profile == 'core':
            absent += ['boto3', 'botocore']
        for name in absent:
            try:
                importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                continue
            raise AssertionError('Minimal dependency environment contains unexpected package: ' + name)
        result['checks'] += ['minimal-dependency-profile']
    if args.profile != 'core':
        import boto3
        import botocore.session
        from botocore.stub import Stubber
        with guard.expect_violation('credentials'):
            botocore.session.get_session().get_credentials()
        client = boto3.client('sts', region_name='us-east-1', aws_access_key_id='testing', aws_secret_access_key='testing')
        identity = {'Account': '000000000000', 'Arn': 'arn:aws:iam::000000000000:user/offline', 'UserId': 'offline'}
        try:
            with Stubber(client) as stub:
                stub.add_response('get_caller_identity', identity, {})
                assert client.get_caller_identity() == identity
                stub.assert_no_pending_responses()
            with guard.expect_violation('cloud-api'):
                client.get_caller_identity()
        finally:
            client.close()
        result['checks'] += ['credential-denial', 'aws-stubber', 'unstubbed-api-denial']
    if args.profile == 'combined':
        count = check_piarun(source) + check_files(source, 'ScoutSuite')
        dist = importlib.metadata.distribution('ScoutSuite')
        from packaging.requirements import Requirement
        declared = {Requirement(line.strip()) for line in (source / 'requirements.txt').read_text().splitlines()
                    if line.strip() and not line.lstrip().startswith('#')}
        assert {Requirement(line) for line in dist.requires} == declared
        check_metadata(dist, source)
        entry = next(ep for ep in dist.entry_points if ep.group == 'console_scripts' and ep.name == 'scout')
        assert entry.value == 'ScoutSuite.__main__:run_from_cli'
        old_argv = sys.argv
        try:
            sys.argv = ['scout', '--help']
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                try:
                    entry.load()()
                except SystemExit as error:
                    assert error.code == 0
                else:
                    raise AssertionError('CLI help did not execute')
            assert 'aws' in stdout.getvalue() and 'azure' in stdout.getvalue() and 'gcp' in stdout.getvalue()
        finally:
            sys.argv = old_argv
        from ScoutSuite.bridge.evidence import EvidenceReader
        from ScoutSuite.bridge.rulesets import Ruleset, as_the_scanner_sees_it
        from piarun.model import Inventory
        from ScoutSuite.output.html import ScoutReport
        from ScoutSuite import ERRORS_LIST
        ERRORS_LIST.clear()
        for provider in ('aws', 'azure', 'gcp'):
            rules = Ruleset(provider, 'default.json')
            check_bridge(provider, rules)
            evidence = EvidenceReader({}, Inventory((), (), ()), None)
            for rule in map(as_the_scanner_sees_it, rules.rules):
                if getattr(rule, 'evidence_policy', None):
                    assert evidence.read(rule, ())['assessment_status'] == 'not_applicable', rule.filename
            with tempfile.TemporaryDirectory() as report_dir:
                report = ScoutReport(provider, 'synthetic', report_dir)
                output = report.save(NOTHING, {}, force_write=True)
                assert Path(output).is_file()
                assert report.encoder.load_from_file('RESULTS')['services'] == {}
        assert not ERRORS_LIST
        origin = json.loads(dist.read_text('direct_url.json'))
        result.update(package_version=dist.version, packaged_files_verified=count,
                      runtime_requirements_verified=len(declared),
                      installed_archive_sha256=origin['archive_info']['hashes']['sha256'])
        result['checks'] += ['all-source-assets-sha256', 'installed-cli-entry',
                            'aws-azure-gcp-rules-and-reports', 'installed-rule-evidence-policies',
                            'piarun-without-scoutsuite', 'default-rulesets-with-piarun']
    guard.assert_no_violations()
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
