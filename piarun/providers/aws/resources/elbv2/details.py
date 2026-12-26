"""Facts about load balancers that need more requests: certificates, targets, web ACLs."""
from piarun.providers.aws.resources.elbv2.waf_exposure import cdn_catalog


async def certificates_of(facade, region, raw_listener):
    """The certificates of a listener as AWS describes it, and whether they could be read."""
    if raw_listener.get('Protocol') not in ('HTTPS', 'TLS'):
        return {'certificate_inventory_status': 'not_applicable', 'certificate_arns': []}
    arn = raw_listener.get('ListenerArn')
    status, certificates = 'unknown', []
    if isinstance(arn, str) and arn:
        status, certificates = await facade.get_listener_certificate_inventory(region, arn)
    return {'certificate_inventory_status': status, 'certificate_arns': certificates}


async def add_targets(facade, region, load_balancers):
    """P3-B: independently collect registered targets. Incomplete AWS APIs are UNKNOWN and never an absent backend."""
    for load_balancer in load_balancers:
        if load_balancer.get('Type') == 'application':
            status, groups = await facade.get_target_group_inventory(region, load_balancer['arn'])
            load_balancer['target_group_inventory_status'] = status
            load_balancer['target_groups'] = groups


async def add_web_acls(facade, region, load_balancers):
    """RC9: AWS WAF association per internet-facing ALB.

    Origin exposure is classified in preprocessing once security groups are resolved from the EC2 inventory.
    """
    for load_balancer in load_balancers:
        if load_balancer.get('Type') == 'application' and load_balancer.get('Scheme') == 'internet-facing':
            # Asked once for a Region; None if it could not be read.
            prefix_lists = await facade.get_prefix_list_names(region, sorted(cdn_catalog()[2]))
            status, acl = await facade.get_web_acl_for_load_balancer(region, load_balancer['arn'])
            load_balancer['waf_web_acl_status'] = status
            load_balancer['waf_web_acl'] = acl
            load_balancer['cdn_prefix_lists'] = prefix_lists
