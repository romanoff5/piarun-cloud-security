"""The Lambda functions of a Region with their role and policy."""
from piarun.providers.aws import get_non_provider_id, normalize_policy_statements, report_failure
from piarun.providers.aws.gaps import record_gap
from piarun.providers.aws.resources.awslambda.function_evidence import add_environment, runtime_lifecycle_status
from piarun.providers.aws.resources.listed import ListedInRegion, picked

FIELDS = {
    'name': 'FunctionName', 'arn': 'FunctionArn', 'runtime': 'Runtime', 'package_type': 'PackageType', 'handler': 'Handler',
    'code_size': 'CodeSize', 'description': 'Description', 'timeout': 'Timeout', 'memory_size': 'MemorySize',
    'last_modified': 'LastModified', 'code_sha256': 'CodeSha256', 'version': 'Version', 'tracing_config': 'TracingConfig',
    'revision_id': 'RevisionId', 'vpc_config': 'VpcConfig'}

NO_POLICY = {'Version': '2012-10-17', 'Id': 'default'}  # What the report shows if AWS says that there is none.


def _statements(policy):
    document = normalize_policy_statements(policy.get('Document')) or {}
    return document.get('Statement') or []


class Functions(ListedInRegion):
    TELLS_IF_INCOMPLETE = True

    async def fetch_all(self):
        await self._keep(self.facade.awslambda.get_functions(self.region), self._parse_function)

    async def _parse_function(self, raw_function):
        """The name or the ARN is necessary. What else AWS leaves out is unknown."""
        function = picked(raw_function, **FIELDS)
        function['name'] = function['name'] or function['arn'].split(':')[-1]
        function['runtime_lifecycle_status'] = runtime_lifecycle_status(function)
        function['role_arn'] = raw_function.get('Role')
        await self._add_role_information(function, function['role_arn'])
        policy, status = await self.facade.awslambda.get_access_policy(function['name'], self.region)
        function['access_policy'] = dict(NO_POLICY, Statement=[]) if status == 'absent' else policy
        if status == 'failed':
            function['access_policy_collection_status'] = 'failed'
        add_environment(function, raw_function.get('Environment'), self.facade.secret_detector)
        return get_non_provider_id(function['name']), function

    async def _add_role_information(self, function, role_arn):
        """Add `execution_role`: the role with the statements of all its managed policies. None if it is unknown.

        `execution_role_collection_status` says why it is None: `failed`, or `absent` if the role does not exist any more.
        """
        role, status = None, 'failed'
        if role_arn is None:
            record_gap('partial', 'lambda', 'FunctionWithoutRole', self.region)
            report_failure(f'AWS did not name the role of the function {function["name"]} in {self.region}')
        else:
            role, status = await self.facade.awslambda.get_role_with_managed_policies(role_arn.split('/')[-1], self.region)
        if role is not None:
            role['policy_statements'] = [statement for policy in role['policies'] for statement in _statements(policy)]
        else:
            function['execution_role_collection_status'] = status
        function['execution_role'] = role
