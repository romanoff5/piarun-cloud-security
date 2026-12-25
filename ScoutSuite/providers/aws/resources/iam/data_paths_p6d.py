"""P6-D read-only AWS path candidates that end at a role with broad data access.

P5-D stops at admin-looking roles. This module reports the same delegation routes, plus
sts:AssumeRole, when they end at a role that can read data across the whole account. Identity
policies only: SCPs, RCPs, resource policies, session policies and runtime are not evaluated, so
every path is POTENTIAL and a role without a complete policy inventory is unknown.
"""
from ScoutSuite.providers.aws.resources.iam.attack_paths_p5d import (
    MAX_DETAILS_PER_RESOURCE, MAX_EDGES, MAX_PAIRS, MAX_TARGETS,
    _arn_account, _node_id, _sources, _workload_routes,
)
from ScoutSuite.providers.aws.resources.iam.policy_accuracy import _regions as granted_regions
from ScoutSuite.providers.aws.resources.iam.policy_accuracy import identity_permission
from ScoutSuite.providers.aws.resources.iam.relationship_graph_b2 import _trust_principal

SCHEMA = 'aws-data-paths-p6d-v1'
# Class: (service, actions, resources that no policy would name). Any one action is enough, and it
# must cover a resource with an arbitrary name: access to named resources is not broad access.
DATA_ACCESS = {
    's3_objects': ('s3', ('s3:GetObject',), ('p6d-synthetic-bucket/P6DObject',)),
    'secrets': ('secretsmanager', ('secretsmanager:GetSecretValue',), ('secret:P6DSynthetic-AbCdEf',)),
    'ssm_parameters': ('ssm', ('ssm:GetParameter', 'ssm:GetParameters', 'ssm:GetParametersByPath'),
                       ('parameter/P6DSynthetic',)),
    'rds_snapshot_sharing': ('rds', ('rds:ModifyDBSnapshotAttribute', 'rds:ModifyDBClusterSnapshotAttribute'),
                             ('snapshot:p6d-synthetic', 'cluster-snapshot:p6d-synthetic')),
}
# Decryption gives no data by itself. It is reported next to a class above, never alone.
SUPPORTING_ACCESS = {
    'kms_decrypt': ('kms', ('kms:Decrypt',), ('key/00000000-0000-4000-8000-000000000000',)),
}


def _access(docs, arn, definition):
    """yes/no/unknown for one class of data in the account that owns ``arn``."""
    service, actions, resources = definition
    partition, account = arn.split(':')[1], _arn_account(arn)
    uncertain = False
    for action in actions:
        regions = [''] if service == 's3' else granted_regions(docs, action, service)
        for region in regions:
            for resource in resources:
                witness = f"arn:{partition}:{service}:{region}:{'' if service == 's3' else account}:{resource}"
                answer = identity_permission(docs, action, witness)
                if answer == 'yes':
                    return 'yes'
                uncertain |= answer == 'unknown'
    return 'unknown' if uncertain else 'no'


def classify_data_access(docs, arn):
    """Return (confirmed classes, supporting classes, whether a class could not be decided)."""
    answers = {name: _access(docs, arn, definition) for name, definition in DATA_ACCESS.items()}
    classes = sorted(name for name, answer in answers.items() if answer == 'yes')
    supporting = sorted(name for name, definition in SUPPORTING_ACCESS.items()
                        if _access(docs, arn, definition) == 'yes')
    return classes, supporting, 'unknown' in answers.values()


def _routes(docs, source_arn, target, services, cache):
    for kind, action, basis in _workload_routes(docs, source_arn, target, services, cache):
        # The ECS agent's execution role is not available to the containers.
        if kind != 'ecs_execution_role_review':
            yield 'data_' + kind, action, basis
    if (_trust_principal(target, source_arn) == 'yes'
            and identity_permission(docs, 'sts:AssumeRole', target['arn']) == 'yes'):
        yield 'data_assume_role', 'sts:AssumeRole', 'scoped identity grant + unconditional role trust'


def annotate_p6d_data_paths(services, selected, account_id):
    """Correlate collected identities and roles. Run after annotate_p5d_attack_paths; no AWS calls."""
    iam = services.get('iam') if 'iam' in selected else None
    if not isinstance(iam, dict):
        return None
    rows, complete = _sources(iam, reset=False)
    census = iam.get('identity_inventory')
    if isinstance(census, dict) and census.get('status') != 'complete':
        complete = False
    graph = iam['data_paths_p6d'] = {
        'schema': SCHEMA, 'status': 'complete' if complete else 'partial', 'edges': {}, 'edges_count': 0,
        'targets_count': 0, 'scenarios_checked': 0,
        'limitations': [
            'Identity policies and role trust only: candidate configuration, not effective authorization',
            'SCP/RCP, resource policies, permissions boundaries, session policies and runtime not simulated',
            'Only access to every resource of a kind is classified; access to one named resource is not',
            'Whether the reachable buckets, secrets, parameters or snapshots hold sensitive data is not known',
        ],
    }
    held, targets = {}, []
    for arn, kind, entity, docs, missing in rows:
        entity['p6d_data_path_status'] = 'unknown'
        entity['p6d_data_path_details'] = []
        entity['p6d_data_access_classes'] = []
        entity['p6d_data_access_status'] = 'unknown'
        if missing or _arn_account(arn) != account_id:
            continue
        classes, supporting, uncertain = classify_data_access(docs, arn)
        entity['p6d_data_access_classes'] = classes + (supporting if classes else [])
        entity['p6d_data_access_status'] = 'broad' if classes else 'unknown' if uncertain else 'none_observed'
        held[arn] = set(classes)
        # Admin-looking roles are P5-D targets already.
        if kind == 'role' and classes and entity.get('p4b_admin_policy_status') != 'admin_policy_candidate':
            targets.append(entity)
    graph['targets_count'] = len(targets)
    if len(targets) > MAX_TARGETS:
        targets, graph['status'] = targets[:MAX_TARGETS], 'partial'
    for source_arn, _, source, docs, _ in rows:
        if source_arn not in held:
            continue
        cache = {}
        for target in targets:
            # A path matters only for data that the source cannot already read.
            gained = sorted(set(target['p6d_data_access_classes']) & set(DATA_ACCESS) - held[source_arn])
            if source_arn == target['arn'] or not gained:
                continue
            if graph['scenarios_checked'] >= MAX_PAIRS:
                graph['status'] = 'partial'
                break
            graph['scenarios_checked'] += 1
            for kind, action, basis in _routes(docs, source_arn, target, services, cache):
                if len(graph['edges']) >= MAX_EDGES:
                    graph['status'] = 'partial'
                    break
                edge = {
                    'id': _node_id(source_arn, target['arn'], kind, action), 'source': source_arn,
                    'target': target['arn'], 'type': kind, 'action': action, 'data_classes': gained,
                    'verification': 'POTENTIAL', 'confidence': 'MEDIUM',
                    'effective_permission_verified': False, 'execution_verified': False,
                    'evidence': {'basis': basis + '; target role gains: ' + ', '.join(gained)},
                }
                graph['edges'][edge['id']] = edge
                source['p6d_data_path_status'] = 'candidate'
                if len(source['p6d_data_path_details']) < MAX_DETAILS_PER_RESOURCE:
                    source['p6d_data_path_details'].append(
                        {**{key: value for key, value in edge.items() if key != 'evidence'},
                         'basis': edge['evidence']['basis']})
                else:
                    source['p6d_data_path_details_truncated'] = True
    graph['edges_count'] = len(graph['edges'])
    return graph
