"""The Lambda functions of a Region with their role and policy."""
from piarun.providers.aws import get_non_provider_id, normalize_policy_statements
from piarun.providers.aws.resources.awslambda.function_evidence import add_environment, runtime_lifecycle_status
from piarun.providers.aws.resources.listed import ListedInRegion, picked

FIELDS = {
    'name': 'FunctionName', 'arn': 'FunctionArn', 'runtime': 'Runtime', 'package_type': 'PackageType', 'handler': 'Handler',
    'code_size': 'CodeSize', 'description': 'Description', 'timeout': 'Timeout', 'memory_size': 'MemorySize',
    'last_modified': 'LastModified', 'code_sha256': 'CodeSha256', 'version': 'Version', 'tracing_config': 'TracingConfig',
    'revision_id': 'RevisionId'}


def _statements(policy):
    document = normalize_policy_statements(policy.get('Document')) or {}
    return document.get('Statement') or []


class Functions(ListedInRegion):
    TELLS_IF_INCOMPLETE = True

    async def fetch_all(self):
        await self._keep(self.facade.awslambda.get_functions(self.region), self._parse_function)

    async def _parse_function(self, raw_function):
        function = picked(raw_function, **FIELDS)
        function['runtime_lifecycle_status'] = runtime_lifecycle_status(function)
        function['role_arn'] = raw_function['Role']
        await self._add_role_information(function, function['role_arn'])
        # A policy that was refused looks the same as none. Only the message tells the difference (an open question).
        function['access_policy'] = await self.facade.awslambda.get_access_policy(function['name'], self.region) or {
            'Version': '2012-10-17', 'Id': 'default', 'Statement': []}
        add_environment(function, raw_function.get('Environment'), self.facade.secret_detector)
        return get_non_provider_id(function['name']), function

    async def _add_role_information(self, function, role_arn):
        """Add `execution_role`: the role with the statements of all its managed policies, or None if it was not read."""
        role = await self.facade.awslambda.get_role_with_managed_policies(role_arn.split('/')[-1])
        if role is not None:
            role['policy_statements'] = [statement for policy in role['policies'] for statement in _statements(policy)]
        function['execution_role'] = role
