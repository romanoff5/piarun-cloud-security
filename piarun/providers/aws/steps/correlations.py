"""Steps that say more than which resources belong together. What they judge is in the modules of the services.

Missing EC2, ACM or Route 53 inventory is unknown there, never a false pass, and no step makes a request.
"""
from piarun.providers.aws import report_failure
from piarun.providers.aws.resources.cis_evidence import annotate_cis_evidence
from piarun.providers.aws.resources.coverage_reconciliation import reconcile_m10q_coverage
from piarun.providers.aws.resources.elbv2.cdn_ranges import active_catalog
from piarun.providers.aws.resources.elbv2.dns_front_door import annotate_load_balancers
from piarun.providers.aws.resources.elbv2.p3b_correlation import correlate_p3b
from piarun.providers.aws.resources.elbv2.p3d_health import annotate_alb_health
from piarun.providers.aws.resources.elbv2.waf_exposure import classify_load_balancer
from piarun.providers.aws.resources.iam.attack_paths_p5d import annotate_p5d_attack_paths
from piarun.providers.aws.resources.iam.data_paths_p6d import annotate_p6d_data_paths, SCHEMA
from piarun.providers.aws.resources.iam.p3d_s3_grants import annotate_instance_s3_grants
from piarun.providers.aws.resources.inspector2.reconciliation import reconcile_inspector_inventory
from piarun.providers.aws.resources.organization_cloudtrail_coverage import reconcile_cloudtrail_organization_coverage
from piarun.providers.aws.resources.rds.p3d_monitoring import correlate_rds_monitoring
from piarun.providers.aws.steps.step import Step


def _classify_waf_protection(data):
    """Without EC2 security groups the origin exposure stays unknown."""
    elbv2 = data.services['elbv2']
    elbv2['cdn_catalog'] = active_catalog()['summary']
    for region in elbv2.get('regions', {}).values():
        for vpc in region.get('vpcs', {}).values():
            for balancer in vpc.get('lbs', {}).values():
                classify_load_balancer(balancer)
    annotate_load_balancers(data.services)


def _attack_paths(data):
    try:
        annotate_p5d_attack_paths(data.services, data.selected, data.account_id)
    except Exception as error:
        report_failure(f'P5-D graph correlation incomplete: {type(error).__name__}')
        data.services['iam']['attack_paths_p5d'] = {
            'schema': 'aws-attack-paths-p5d-v1', 'status': 'unknown',
            'nodes': {}, 'edges': {}, 'nodes_count': 0, 'edges_count': 0}


def _data_paths(data):
    try:
        annotate_p6d_data_paths(data.services, data.selected, data.account_id)
    except Exception as error:
        report_failure(f'P6-D graph correlation incomplete: {type(error).__name__}')
        data.services['iam']['data_paths_p6d'] = {'schema': SCHEMA, 'status': 'unknown', 'edges': {}, 'edges_count': 0}


BEFORE_BUCKETS = (
    Step('waf-protection', ('elbv2',), _classify_waf_protection),
    Step('load-balancer-exposure', ('elbv2',), lambda data: correlate_p3b(data.services, data.selected)),
    Step('load-balancer-health', ('elbv2',), lambda data: annotate_alb_health(data.services)),
    Step('instance-bucket-grants', ('ec2',), lambda data: annotate_instance_s3_grants(data.services, data.selected)),
    Step('database-monitoring', ('rds',), lambda data: correlate_rds_monitoring(data.services, data.selected)))
AFTER_BUCKETS = (
    Step('benchmark-evidence', (), lambda data: annotate_cis_evidence(data.services, data.selected, data.account_id)),
    Step('attack-paths', ('iam',), _attack_paths),
    Step('data-paths', ('iam',), _data_paths))
RECONCILIATIONS = (
    Step('inspector-inventory', ('inspector2',), lambda data: reconcile_inspector_inventory(data.services, data.selected)),
    Step('service-coverage', (), lambda data: reconcile_m10q_coverage(data.services, data.selected, data.account_id)),
    Step('trail-coverage', (),
         lambda data: reconcile_cloudtrail_organization_coverage(data.services, data.selected, data.account_id)))
