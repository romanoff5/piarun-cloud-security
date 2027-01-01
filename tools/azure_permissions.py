"""Writes docs/azure/PERMISSIONS.md and the custom role beside it from the declared reads of the independent Azure route.

    python tools/azure_permissions.py          check that both files are what the collectors need
    python tools/azure_permissions.py --write  write them again after a change of a collector
"""
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from piarun.providers.azure.manifest import OPERATIONS  # noqa: E402
from piarun.scan.azure import AZURE_CATALOG  # noqa: E402


FOUNDATION = {key: spec for key, spec in OPERATIONS.items() if spec.supported}  # Which subscriptions there are.
FOLDER = ROOT / 'docs/azure'
MATRIX, ROLE = FOLDER / 'PERMISSIONS.md', FOLDER / 'piarun-azure-reader-role.json'
SCOPE = '/subscriptions/SUBSCRIPTION_ID'
HEAD = """# Permissions of the independent Azure route

Written by `tools/azure_permissions.py` from the declared reads of the collectors. Do not edit it by hand.
How to grant the permissions is in the [guide](../wiki/Azure-Authentication-and-Permissions.md). The installed `scout azure`
command uses the earlier route, which needs others. The names of the actions and Graph permissions were compared with the
documentation of Microsoft on 2027-01-01. No request was made to a live tenant.

Every request is a `GET`. The route reads no secret, key, connection string or application setting, and no content of a
storage account or database.
"""


def arm_actions(optional=False):
    """optional: those of reads that only a rule profile turns on."""
    declared = {op.permission for op in AZURE_CATALOG.operations
                if not op.graph and (op.key in AZURE_CATALOG.optional) == optional}
    return sorted(declared if optional else declared | {spec.permission for spec in FOUNDATION.values()})


def role():
    return {'Name': 'Piarun Azure Reader', 'IsCustom': True,
            'Description': 'Reads the configuration that the independent Azure route of Piarun Cloud Security assesses.',
            'Actions': arm_actions(), 'NotActions': [], 'DataActions': [], 'NotDataActions': [], 'AssignableScopes': [SCOPE]}


def _table(names, rows):
    lines = [names, ['---'] * len(names), *rows]
    return '\n'.join(f'| {" | ".join(line)} |' for line in lines) + '\n'


def _reads(graph, optional):
    chosen = [op for op in AZURE_CATALOG.operations if op.graph == graph and (op.key in AZURE_CATALOG.optional) == optional]
    return [[f'`{op.key}`', f'`{op.permission}`', op.version] for op in sorted(chosen, key=lambda op: op.key)]


def matrix():
    names = ['Read', 'Permission', 'API version']
    foundation = [[f'`{key.value}`', f'`{spec.permission}`', spec.version] for key, spec in FOUNDATION.items()]
    gaps = sorted([f'`{gap.operation}`', f'`{gap.reason}`'] for gap in AZURE_CATALOG.gaps)
    parts = [HEAD,
             '## Azure Resource Manager\n\nThe [custom role](piarun-azure-reader-role.json) has exactly these actions.\n',
             _table(names, foundation + _reads(False, False)),
             '## Azure Resource Manager, only with a rule profile\n\nNot in the role. Add an action if the profile lists its '
             'read in `optional_reads`.\n', _table(names, _reads(False, True)),
             '## Microsoft Graph\n\nFor the service `aad`. These are granted to an application and not by an Azure role.\n',
             _table(names, _reads(True, False)),
             '## Microsoft Graph, only with a rule profile\n', _table(names, _reads(True, True)),
             '## What the route does not read\n\nNo permission closes these gaps. A report lists those of its services.\n',
             _table(['Evidence', 'Reason'], gaps)]
    return '\n'.join(parts)


def files():
    return {MATRIX: matrix(), ROLE: json.dumps(role(), indent=2) + '\n'}


def main(arguments):
    if arguments == ['--write']:
        for path, text in files().items():
            path.write_text(text, encoding='utf-8', newline='\n')
        return 0
    stale = [path for path, text in files().items() if not path.exists() or path.read_text(encoding='utf-8') != text]
    for path in stale:
        print(f'{path.relative_to(ROOT).as_posix()} is not what the collectors need; run tools/azure_permissions.py --write')
    return bool(stale)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
