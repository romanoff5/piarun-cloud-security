"""Rule profiles for synthetic tenants, and what a report says about the objects that they name."""
import asyncio

from piarun.scan.azure.profile_report import with_profile
from piarun.scan.azure.rule_profile import check_profile
from tests.contract.azure_bridge_harness import FIRST, RUN, arm_id, assess, record, source_of
from tests.contract.azure_report_cases import report_of, tenant_cloud


DISK, CMK = 'Microsoft.Compute/disks', 'azure.compute.managed-disk-cmk-required'
POLICY = 'DDDDDDDD-0000-4000-8000-00000000000A'


def document(settings=None, **fields):
    return {'format': 'piarun-azure-rule-profile', 'format_version': 1, 'name': 'synthetic', 'version': '1',
            'settings': settings or {}, **fields}


def disks(*identities):
    return document({'infrastructure': {'compute': {'cmk_disk_ids': list(identities)}}})


def decided(profile, cloud, services, requested=(FIRST,)):
    """The report of an assessment with a profile."""
    profile = check_profile(profile)
    found = asyncio.run(assess(cloud, services, requested=requested, rules=profile.rules(RUN.time, requested),
                               source=source_of(cloud, enabled=profile.optional_reads)))
    return with_profile(report_of(found), found.scopes, profile)


def cloud_with_disk():
    identity = arm_id(FIRST, DISK, 'data')
    return identity, tenant_cloud().put(FIRST, DISK, record(identity, properties={
        'encryption': {'type': 'EncryptionAtRestWithPlatformKey'}}))


def named(report):
    return [(gap.status.value, gap.operation) for gap in report.results.inventory.gaps if 'profile_object' in gap.reason]


def lacking(report):
    """Rules whose findings say that an object of the profile is missing."""
    return {one.rule_id for one in report.results.findings if any('profile_object' in gap.reason for gap in one.gaps)}
