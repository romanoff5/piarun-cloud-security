"""Offline smoke for Azure modules imported from the installed prototype."""
import asyncio
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import socket
import sys


def inventory():
    packages = {}
    for dist in importlib.metadata.distributions():
        metadata = dist.metadata
        licences = sorted(str(path) for path in (dist.files or ()) if '.dist-info/' in path.as_posix()
                          and path.name.upper().startswith(('LICENSE', 'NOTICE', 'COPYING')))
        declared = metadata.get('License-Expression')
        if not declared:
            label = (metadata.get('License') or '').strip()
            declared = label if 0 < len(label) <= 120 and '\n' not in label else [
                value for value in metadata.get_all('Classifier', []) if value.startswith('License ::')]
        if not declared:
            declared = 'See installed notice'
        packages[metadata['Name']] = {'version': dist.version, 'licence': declared, 'notice_files': licences}
    return packages


def verify_saved(output, accepted):
    from piarun.contracts.azure import read_tenant_report
    from piarun.scan.azure.exceptions import with_exceptions
    from piarun.scan.azure.replay import replay, replayed_report
    from tests.contract.azure_report_cases import HTTPS, SECRET, finding

    payload = read_tenant_report(output)
    restored = replayed_report(replay(payload, 'installed-azure'))
    assert len(finding(restored, HTTPS).flagged) == 2
    assert len(finding(with_exceptions(restored, accepted), HTTPS).excepted) == 1
    assert SECRET not in repr(payload)


def exercise(folder):
    from piarun.contracts.azure import write_tenant_report
    from piarun.engine import path_of
    from piarun.report.azure import AzurePage
    from piarun.scan.azure.exceptions import with_exceptions
    from tests.contract.azure_bridge_harness import FIRST, SECOND, assess
    from tests.contract.azure_report_cases import HTTPS, SECRET, finding, report_of, tenant_cloud

    cloud = tenant_cloud()
    results = asyncio.run(assess(cloud, {'storageaccounts', 'network'}, requested=(FIRST, SECOND)))
    report = report_of(results)
    finding_before = finding(report, HTTPS)
    assert len(finding_before.flagged) == 2
    accepted = {finding_before.service: {HTTPS: [path_of(finding_before.flagged[0])]}}
    report = with_exceptions(report, accepted)
    assert len(finding(report, HTTPS).excepted) == 1
    reused = 0
    for suffix in ('.js', '.db'):
        output = folder / ('synthetic' + suffix)
        if output.is_file():
            verify_saved(output, accepted)
            reused += 1
        write_tenant_report(output, report)
        verify_saved(output, accepted)
    assert reused in (0, 2)
    page = AzurePage('Installed synthetic Azure', report.details)
    rendered = page.render(report.results)
    assert FIRST in rendered and SECRET not in rendered
    return reused


def main(version, folder):
    sys.path.insert(0, str(Path(__file__).parent))
    from tests.offline import OfflineGuard

    guard = OfflineGuard(required_providers=('azure',)).install()
    with guard.expect_violation('network'):
        socket.getaddrinfo('offline.invalid', 443)
    import azure.identity.aio
    import piarun

    assert Path(piarun.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
    for module in ('ScoutSuite', 'botocore', 'google', 'kubernetes', 'piarun.providers.aws'):
        assert importlib.util.find_spec(module) is None, module
    assert importlib.metadata.version('piarun-azure-prototype') == version
    reused = exercise(folder)
    guard.assert_no_violations()
    print(json.dumps({'version': version, 'python': sys.version.split()[0],
                      'previous_reports_replayed': reused, 'packages': inventory()}))


if __name__ == '__main__':
    main(sys.argv[1], Path(sys.argv[2]))
