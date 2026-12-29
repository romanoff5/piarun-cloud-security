"""All steps that join the services of AWS, in their order. Later steps read what earlier ones wrote."""
from piarun.providers.aws.steps import (
    buckets, emr_clusters, exposed_balancers, exposed_databases, exposed_instances, flow_logs, group_usage, group_users,
    instances, load_balancers, network_acls, peering, places, roles, rule_names, snapshots, surface)
from piarun.providers.aws.steps.correlations import AFTER_BUCKETS, BEFORE_BUCKETS, RECONCILIATIONS
from piarun.providers.aws.steps.scan_data import ScanData
from piarun.providers.aws.steps.step import Step, run_steps

STEPS = (
    Step('subnet-places', (), places.place_subnets),
    Step('group-places', ('ec2',), places.place_groups),
    Step('group-names', ('ec2',), rule_names.name_grants),
    Step('instance-zones', ('ec2',), instances.count_zones),
    Step('last-snapshots', ('ec2',), snapshots.date_last_snapshots),
    Step('role-instances', ('ec2', 'iam'), instances.name_instances_of_roles),
    Step('network-instances', ('ec2', 'vpc'), instances.name_instances_of_networks),
    Step('group-build-projects', ('ec2', 'codebuild'), group_users.name_build_projects),
    Step('role-functions', ('awslambda', 'iam'), roles.name_functions_of_roles),
    Step('load-balancer-groups', ('elbv2', 'ec2'), load_balancers.join_groups_of_balancers),
    *BEFORE_BUCKETS,
    Step('bucket-identities', ('s3', 'iam'), buckets.name_identities_of_buckets),
    *AFTER_BUCKETS,
    Step('classic-tls-policies', ('elb',), load_balancers.describe_classic_tls),
    Step('cluster-networks', ('emr', 'ec2', 'vpc'), emr_clusters.place_clusters),
    Step('network-names', ('ec2',), rule_names.name_networks),
    *RECONCILIATIONS,
    Step('old-surfaces', (), surface.clear_surfaces),
    Step('group-users', ('ec2',), group_users.name_users_of_groups),
    Step('group-usage', ('ec2',), group_usage.mark_unknown_usage),
    Step('stack-roles', ('cloudformation',), roles.name_roles_of_stacks),
    Step('network-acls', ('vpc',), network_acls.join_network_acls),
    Step('flow-logs', ('vpc',), flow_logs.join_flow_logs),
    Step('peering-connections', ('vpc',), peering.join_peering_connections),
    Step('instance-surface', ('ec2',), exposed_instances.show_instances),
    Step('classic-load-balancer-surface', ('elb',), exposed_balancers.show_classic_balancers),
    Step('load-balancer-surface', ('elbv2',), exposed_balancers.show_balancers),
    Step('cache-surface', ('elasticache',), lambda data: exposed_databases.show_databases(data, 'elasticache', 'clusters')),
    Step('database-surface', ('rds',), lambda data: exposed_databases.show_databases(data, 'rds', 'instances')),
    Step('warehouse-surface', ('redshift',), lambda data: exposed_databases.show_databases(data, 'redshift', 'clusters')),
    Step('surface-summaries', (), surface.join_surfaces))


def join_services(data: ScanData) -> None:
    """Join the services of a scan. The results are in the services and in the other fields of the data."""
    run_steps(data, STEPS)
