"""Evidence about ECS: clusters and task definitions."""
from ScoutSuite.core.evidence.states import _secret_detection_status


def classify_ecs_environment_secrets(task):
    return _secret_detection_status(task, 'environment_secret_status')


def classify_ecs_writable_root(task):
    if not isinstance(task, dict):
        return 'unknown'
    status = task.get('writable_root_filesystem_status')
    if status == 'not_applicable':
        return 'not_applicable'
    if task.get('writable_root_filesystem_observation_complete') is not True:
        return 'unknown'
    return {'writable': 'insecure', 'read_only': 'secure'}.get(status, 'unknown')


def classify_ecs_task_privilege(task):
    if not isinstance(task, dict):
        return 'unknown'
    if task.get('has_privileged_container') is True:
        return 'insecure'
    if task.get('privilege_observation_complete') is not True:
        return 'unknown'
    if task.get('has_privileged_container') is False:
        return 'secure'
    return 'unknown'


def classify_ecs_container_insights(cluster):
    """Only explicit ECS Container Insights settings constitute evidence."""
    if not isinstance(cluster, dict):
        return 'unknown'
    mode = cluster.get('container_insights')
    if mode in ('enabled', 'enhanced'):
        return 'secure'
    if mode == 'disabled':
        return 'insecure'
    return 'unknown'


POLICIES = {
    'ecs-environment-secrets-v1': classify_ecs_environment_secrets,
    'ecs-container-insights-v1': classify_ecs_container_insights,
    'ecs-task-privileged-v1': classify_ecs_task_privilege,
    'ecs-readonly-root-v1': classify_ecs_writable_root,
}
