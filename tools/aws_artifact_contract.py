"""The AWS-only artifact contract: the explicit allowlist, the prohibited names, the mandatory notices.

Shared by the verifier and its tests. Provisional until T48-03 fixes the allowlist and the owner decides OD-48-1
(distribution name), OD-48-2 (sdist tests) and Q-1 (the viewer folders that today come from the inherited assets).
The contract fails closed: a payload path that no rule permits is an error, never a warning.
"""
import re

SCHEMA = 'piarun-aws-artifact-manifest/1'

# Application payload areas, from .scratch/pci-08/spec.md section 2. Exact paths or folder prefixes.
PAYLOAD_AREAS = (
    'piarun/model/', 'piarun/engine/', 'piarun/contracts/', 'piarun/providers/', 'piarun/rules/', 'piarun/report/',
    'piarun/scan/',  # Ticket 47 owns the scan orchestration; the area is allowed once it exists.
)
# Files at the package root.
PAYLOAD_ROOT_FILES = ('piarun/__init__.py',)
# Metadata and notice files outside the payload. A wheel keeps them under <name>.dist-info/, an sdist at the
# top level under the single distribution folder. Both are format-specific: see aws_artifact_checks.
DIST_INFO_SUFFIXES = ('METADATA', 'PKG-INFO', 'WHEEL', 'RECORD', 'entry_points.txt', 'top_level.txt', 'AUTHORS.rst')
NOTICE_SUFFIXES = ('LICENSE', 'NOTICE.md', 'CHANGES.md', 'licenses/Apache-2.0.txt')

# Prohibited provider subpackages anywhere inside the payload (not only below piarun/providers/).
PROVIDER_FOLDERS = ('azure', 'kubernetes', 'gcp', 'aliyun', 'oci', 'digitalocean', 'alibaba')
PROVIDER_PAYLOAD = ('ScoutSuite/', '.reference/', 'docker/', 'tests/', 'tools/', 'docs/', 'constraints/', 'scripts/')

# Payload file types. An unknown extension is an error.
PAYLOAD_SUFFIXES = ('.py', '.json', '.js', '.css', '.html', '.ico')

# Distribution metadata of each format: where METADATA/PKG-INFO, notices and entry points live.
WHEEL_DIST_INFO = re.compile(r'^[^/]+\.dist-info/')
METADATA_NAMES = ('METADATA', 'PKG-INFO')
ENTRY_POINT_FILES = ('entry_points.txt',)
NOTICES = ('LICENSE', 'NOTICE.md', 'CHANGES.md', 'licenses/Apache-2.0.txt')

# Dependencies that no AWS-only artifact may declare (PCI-08 spec sections 1 and 2).
PROHIBITED_DEPENDENCIES = (
    'azure', 'msal', 'msgraph', 'google', 'grpcio', 'kubernetes', 'aliyun', 'oci', 'pydo', 'aiohttp', 'yarl',
    'cherrypy', 'coloredlogs', 'netaddr', 'policyuniverse', 'sqlitedict', 'scoutsuite',
)
PROHIBITED_PREFIX = re.compile(r'^(azure|msal|msgraph|google|aliyun)([-_.]|$)')

# Imports and dynamic mechanisms that piarun source may not contain (T48-01 inventory section 1).
FORBIDDEN_IMPORTS = ('ScoutSuite', 'azure', 'msrestazure', 'google', 'googleapiclient', 'kubernetes', 'oci',
                     'aliyunsdkcore', 'aiohttp', 'yarl')
DYNAMIC_IMPORTS = ('__import__', 'import_module', 'runpy')

# Entry points may target the new package only; these roots of the inherited runtime are prohibited.
INHERITED_ENTRY_ROOTS = ('ScoutSuite',)