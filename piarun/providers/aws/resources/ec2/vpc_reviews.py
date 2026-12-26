"""What is said about instances and security groups when all of a Region are known."""
from piarun.providers.aws.resources.ec2.direct_https import classify_direct_public_https
from piarun.providers.aws.resources.ec2.p2_checks import annotate_egress, annotate_ssh_key_reuse


def _status(failed, *place):
    return 'failed' if place in failed else 'complete'


def add_inventory_status(vpcs, region, failed):
    """"Not used" and "no instances" are conclusions about two lists, so keep whether they were read.

    failed: (region, VPC, list) of the lists that were not.
    """
    for vpc_id, vpc in vpcs.items():
        vpc['instances_inventory_status'] = _status(failed, region, vpc_id, 'instances')
        for group in vpc.get('security_groups', {}).values():
            group['usage_inventory_status'] = _status(failed, region, vpc_id, 'network_interfaces')


def review(vpcs):
    """Egress of groups that are in use, shared SSH keys, and instances that anybody can reach by HTTPS."""
    annotate_egress(vpcs)
    annotate_ssh_key_reuse(vpcs)
    for vpc in vpcs.values():
        groups = vpc.get('security_groups')
        for instance in vpc.get('instances', {}).values():
            instance['public_https_status'] = classify_direct_public_https(instance, groups)
