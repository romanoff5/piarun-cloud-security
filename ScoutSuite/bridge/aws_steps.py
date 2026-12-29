"""The steps of piarun that join the AWS services, for the provider of the inherited program."""
from piarun.providers.aws.resources.ec2.cidr_names import CidrNames
from piarun.providers.aws.steps.order import join_services
from piarun.providers.aws.steps.scan_data import ScanData
from ScoutSuite.core.fs import read_ip_ranges


def join_services_of(provider, ip_ranges, name_key):
    """Join the services of a provider. ip_ranges: files with names of networks, name_key: the key of the name."""
    ranges = [entry for file in ip_ranges or [] for entry in read_ip_ranges(file)]
    data = ScanData(provider.services, provider.service_list, provider.account_id, getattr(provider, '_regions_limited', None),
                    CidrNames(ranges, name_key) if ip_ranges else None)
    join_services(data)
    # The report has these under the names that its pages know.
    provider.sg_map, provider.subnet_map, provider.service_groups = data.group_places, data.subnet_places, data.surfaces
