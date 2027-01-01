"""The Regions of a scan: offered by the SDK for the service, chosen by the user, and switched on in the account."""
from boto3.session import Session

from piarun.providers.aws.concurrency import run_concurrently
from piarun.providers.aws.gaps import record_gap

# Endpoint metadata is local; never derive sovereign region lists from a commercial-only hard-coded Region.
HOMES = {'aws': 'us-east-1', 'aws-us-gov': 'us-gov-west-1', 'aws-cn': 'cn-north-1'}
# Names of the SDK, where they are not ours. Cognito is one service for us and two for the SDK.
SDK_NAMES = {'cognito': ('cognito-idp', 'cognito-identity'), 'eventbridge': ('events',), 'msk': ('kafka',)}


async def build_region_list(session, service: str, chosen_regions=None, excluded_regions=None, partition_name='aws') -> list:
    """No Region and a gap if the SDK knows none. Without an answer about switched off Regions all stay, with a gap."""
    home = HOMES.get(partition_name, getattr(session, 'region_name', None))
    if not home:
        raise ValueError('No AWS partition endpoint available')
    regions = await _offered(Session(region_name=home), service, partition_name)
    # No unreviewed EKS commercial-region fallback for other partitions.
    if not regions:
        record_gap('failed', 'aws', 'RegionModelUnavailable')
        return []
    regions = selected(regions, chosen_regions, excluded_regions)
    not_opted_in = await _switched_off(session, _probe_regions(session, home, regions, chosen_regions))
    if not_opted_in is None:
        record_gap('partial', 'aws', 'RegionOptInUnverified')
        return regions
    return [region for region in regions if region not in not_opted_in]


def selected(regions: list, chosen: list | None, excluded: list | None) -> list:
    """The Regions that the user wants, in their order. Nothing chosen means all, and an exclusion wins over a choice."""
    return [region for region in regions if (not chosen or region in chosen) and region not in (excluded or ())]


async def _offered(sdk, service, partition_name):
    names = SDK_NAMES.get(service, (service,))
    available_services = await run_concurrently(sdk.get_available_services)
    if not all(name in available_services for name in names):
        raise ValueError('AWS service not supported by installed SDK: ' + service)
    first, *others = [await run_concurrently(lambda name=name: sdk.get_available_regions(name, partition_name))
                      for name in names]
    return [region for region in first if all(region in other for other in others)]


def _probe_regions(session, home, regions, chosen):
    """Where to ask for the opt-in status: only endpoints in the same partition."""
    configured = getattr(session, 'region_name', None)
    candidates = [home, *([configured] if isinstance(configured, str) else []),
                  *(region for region in chosen or [] if region in regions)]
    return list(dict.fromkeys(candidates))


async def _switched_off(session, probe_regions):
    """The Regions that are not switched on, or None if no endpoint answers."""
    for candidate in probe_regions:
        try:
            response = await run_concurrently(
                lambda candidate=candidate: session.client('ec2', region_name=candidate).describe_regions(
                    AllRegions=True, Filters=[{'Name': 'opt-in-status', 'Values': ['not-opted-in']}]))
            return {item['RegionName'] for item in response.get('Regions', [])
                    if isinstance(item, dict) and 'RegionName' in item}
        except Exception:
            continue
    return None
