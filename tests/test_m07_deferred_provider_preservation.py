"""Azure/GCP drift gate: no file and no SDK of these providers changes by accident.

The owner ended the freeze on 2026-12-26 (E-56). Every change is still named here, with its reason.

Checks the committed pre-M07 Azure/GCP provider trees without importing SDKs,
discovering credentials, starting processes or accessing the network.
"""
import hashlib
import json
from pathlib import Path

import pytest

from tests.fixtures import ROOT


MANIFEST = ROOT / 'tests' / 'data' / 'm07-provider-preservation.json'
PROVIDER_ROOT = ROOT / 'ScoutSuite' / 'providers'
REQUIREMENTS = ROOT / 'requirements.txt'

# M11 is the single explicitly-authorized exception to the M07 frozen baseline.
# The manifest is deliberately not rebaselined; unrelated provider files remain hash-gated.
M11_ALLOWED = {
    'gcp': frozenset({
        'facade/kms.py', 'facade/stackdrivermonitoring.py',
        'resources/stackdrivermonitoring/monitoring_alert_policies.py',
    }),
    'azure': frozenset({
        'facade/sqldatabase.py',
        'resources/sqldatabase/database_threat_detection_policies.py',
        'resources/sqldatabase/server_security_alert_policies.py',
    }),
}
# Python 3.14 compatibility: only targeted syntax/deprecation fixes are allowed.
# Unlike M11_ALLOWED, these are fixed Git blob hashes, not a blanket exemption.
# The original M07 manifest and Azure/GCP dependency pins remain unchanged.
PY314_COMPAT_BLOBS = {
    'azure': {
        'facade/securitycenter.py': '419ebb531e42d5e001281db40c67f1c841d3ab5e',
        'facade/storageaccounts.py': '51edc0fa8fef46d036717334a33ca1337d658829',
    },
    'gcp': {
        'facade/gce.py': '1dc0c02a9d41b2c2f768a815803ac8bedbcd6513',
    },
}
# PCI-02A (approved by the owner): one collector keeps no values (2026-12-25), and a failed list of projects is a gap
# (2026-12-26, ticket 103; the file also has a change for Python 3.14). Exactly these files, exactly this content.
PCI02A_BLOBS = {
    'azure': {},
    'gcp': {
        'facade/base.py': '30e8d35b4d6e3e07db3784113fc0390a20383cbe',
        'resources/functions/functions_v1.py': '2a8ad950d62aadafd529594700687f75b8806e10',
        'resources/functions/functions_v2.py': '59ba3192eaf74b38062587512312b9f1c9b8878a',
        'resources/functions/utils.py': 'd30dd4a936edc792b9cb824ef50ff2a9926358d1',
    },
}
# PCI-04 (approved by the owner on 2026-12-26, ticket 95): five rules name each port and not the list of ports. Exactly
# these files, exactly this content. Its two repaired rulesets were for old CIS versions and are gone (E-91).
PCI04_BLOBS = {
    'azure': {
    },
    'gcp': {
        'rules/findings/computeengine-firewall-rule-allows-all-ports.json': '7d1f25c8e0ee2cf86d33f9520f408f1378ae993a',
        'rules/findings/computeengine-firewall-rule-allows-internal-traffic.json': '489f7548eb4d2ed673c0b0d229cf32ff9e0c122f',
        'rules/findings/computeengine-firewall-rule-allows-port-range.json': 'ac49c06751a561c027bafefdfbbe40ce87b92db1',
        'rules/findings/computeengine-firewall-rule-opens-all-ports-to-all.json': 'ff956ddc8a9093c757ae04786e97bad3b2106e65',
        'rules/findings/computeengine-firewall-rule-opens-sensitive-port-to-all.json':
            '5dce06f35d4906c2af8adadca377c7454fadc953',
    },
}
# E-91 (ticket 116): no old CIS versions. The record names each file without its numbers, and the rulesets that are gone.
OLD_CIS = json.loads((ROOT / 'tests/data/old-cis-versions-removed.json').read_text(encoding='utf-8'))
REVIEWED_BLOBS = {provider: {**PY314_COMPAT_BLOBS[provider], **PCI02A_BLOBS[provider], **PCI04_BLOBS[provider],
                             **OLD_CIS['files'][provider]} for provider in PY314_COMPAT_BLOBS}

M11_DEPENDENCIES = {
    'google-cloud-kms==1.3.0': 'google-cloud-kms==3.17.0',
    'google-cloud-monitoring==1.1.0': 'google-cloud-monitoring==2.31.0',
    'azure-mgmt-sql==1.0.0': 'azure-mgmt-sql==4.0.0',
}

# E-56: CVE-2024-35255 (ticket 62).
SECURITY_DEPENDENCIES = {'azure-identity==1.5.0': 'azure-identity==1.27.1'}
REVIEWED_DEPENDENCIES = {**M11_DEPENDENCIES, **SECURITY_DEPENDENCIES}


def _expected():
    data = json.loads(MANIFEST.read_text(encoding='utf-8'))
    assert data['schema_version'] == 1
    assert data['path_prefix'] == 'ScoutSuite/providers'
    assert data['content_hash'] == 'git-blob-sha1-lf-normalized'
    return data


def _blob_sha(path: Path) -> str:
    """Use Git's blob hash to compare against the committed tree on both OSes."""
    content = path.read_bytes().replace(b'\r\n', b'\n')
    header = b'blob ' + str(len(content)).encode('ascii') + b'\0'
    return hashlib.sha1(header + content).hexdigest()


@pytest.mark.parametrize('provider', ('azure', 'gcp'))
def test_deferred_provider_source_rules_and_assets_are_unchanged(provider):
    snapshot = _expected()['providers'][provider]
    expected = snapshot['files']
    root = PROVIDER_ROOT / provider
    actual_paths = {
        path.relative_to(root).as_posix(): path
        for path in root.rglob('*')
        if path.is_file() and path.suffix in ('.py', '.json')
    }

    assert set(OLD_CIS['removed'][provider]) <= set(expected) - set(actual_paths)
    missing = sorted(set(expected) - set(actual_paths) - set(OLD_CIS['removed'][provider]))
    unexpected = sorted(set(actual_paths) - set(expected))
    assert not missing, f'{provider} files removed: {missing[:12]}'
    assert not unexpected, f'{provider} files added: {unexpected[:12]}'

    # Later changes must match exactly the reviewed blobs.
    # All other Azure/GCP sources remain protected by the original M07 hashes.
    for name, approved_hash in REVIEWED_BLOBS[provider].items():
        assert name in expected, f'Unrecognized compatibility exception: {name}'
        assert _blob_sha(actual_paths[name]) == approved_hash, (
            f'Unreviewed source change: {provider}/{name}'
        )
    changed = sorted(
        name for name, path in actual_paths.items()
        if name not in M11_ALLOWED[provider]
        and name not in REVIEWED_BLOBS[provider]
        and _blob_sha(path) != expected[name]
    )
    assert not changed, (
        f'{provider} SDK/collector/rule content drift: {changed[:12]}. '
        'A deliberate change needs a ticket and an entry with its reason in this file; '
        'do not regenerate golden hashes to pass.'
    )

    assert M11_ALLOWED[provider] <= set(expected)
    assert all(_blob_sha(actual_paths[name]) != expected[name]
               for name in M11_ALLOWED[provider]), 'M11 file unexpectedly reverted'

    assert sum(name.endswith('.py') for name in expected) == snapshot['counts']['python']
    assert sum(name.endswith('.json') for name in expected) == snapshot['counts']['json']
    assert sum(
        name.startswith('rules/findings/') for name in expected
    ) == snapshot['counts']['finding_rules']


def test_deferred_azure_gcp_dependency_constraints_are_unchanged():
    snapshot = _expected()
    lines = REQUIREMENTS.read_text(encoding='utf-8').splitlines()
    begin = lines.index('# GCP Provider')
    end = lines.index('# Aliyun / Alibaba Cloud Provider', begin + 1)
    actual = [
        line.strip() for line in lines[begin + 1:end]
        if line.strip() and not line.lstrip().startswith('#')
    ]
    approved_lines = [REVIEWED_DEPENDENCIES.get(line, line)
                      for line in snapshot['dependency_lines']]
    assert actual == approved_lines, (
        'M07 preservation: declared Azure/GCP dependencies changed. '
        'Name the change and its reason in this file, and record new compatibility evidence.'
    )
