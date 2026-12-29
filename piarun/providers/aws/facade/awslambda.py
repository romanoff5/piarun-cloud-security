"""Lambda functions, their policies, and the roles that they run with."""
import json

from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, IncompleteList, report_failure, run_concurrently
from piarun.providers.aws.facade.details import report_unless_gone
from piarun.providers.aws.facade.listings import every_page
from piarun.providers.aws.gaps import error_code


async def _add_document(client, policy):
    """Add the `Document` of the version that is in force. It stays missing if AWS names no version or no document."""
    arn = policy['PolicyArn']
    answer = await run_concurrently(lambda: client.get_policy(PolicyArn=arn))
    version = answer.get('Policy', {}).get('DefaultVersionId')
    if version is None:
        return
    answer = await run_concurrently(lambda: client.get_policy_version(PolicyArn=arn, VersionId=version))
    if 'Document' in answer.get('PolicyVersion', {}):
        policy['Document'] = answer['PolicyVersion']['Document']


class LambdaFacade(AWSBaseFacade):
    async def get_functions(self, region: str) -> list:
        """The functions, or an empty IncompleteList if the first page was not read."""
        reading = AWSFacadeUtils.get_all_pages('lambda', region, self.session, operation='list_functions', key='Functions')
        try:
            functions = await reading
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('lambda', error, 'ListFunctions', region)
            report_failure(f'ListFunctions failed in {region}: {type(error).__name__}: {error}')
            functions = IncompleteList()
        return functions

    async def get_access_policy(self, function_name: str, region: str) -> tuple[dict | None, str]:
        """The policy of a function and `complete`, or None and `absent` if it has none, or None and `failed`: not read."""
        try:
            functions_client = AWSFacadeUtils.get_client('lambda', self.session, region)
            text = (await run_concurrently(lambda: functions_client.get_policy(FunctionName=function_name))).get('Policy')
            return (json.loads(text), 'complete') if text else (None, 'absent')
        except Exception as error:
            if error_code(error) == 'ResourceNotFoundException':  # That is how AWS says that there is no policy.
                return None, 'absent'
            AWSFacadeUtils.record_listing_failure('lambda', error, 'GetPolicy', region)
            report_failure(f'Failed to read the policy of the function {function_name} in {region}: '
                           f'{type(error).__name__}: {error}')
            return None, 'failed'

    async def get_role_with_managed_policies(self, role_name: str, region: str) -> tuple[dict | None, str]:
        """The role with its managed policies in `policies`, each with its `Document`, and `complete`.

        None and `failed` if any part was not read, or None and `absent` if the role or a policy was deleted meanwhile.
        region: that of the function, which has the gap.
        """
        try:
            iam_client = AWSFacadeUtils.get_client('iam', self.session)
            role = (await run_concurrently(lambda: iam_client.get_role(RoleName=role_name)))['Role']
            policies = await every_page(iam_client, 'list_attached_role_policies', 'AttachedPolicies', RoleName=role_name)
            for policy in policies:  # One after the other, so that a refusal costs one request and not one for each.
                await _add_document(iam_client, policy)
            return {**role, 'policies': policies}, 'complete'
        except Exception as error:
            report_unless_gone(f'the role {role_name} of a function', error, 'NoSuchEntity')
            if error_code(error) == 'NoSuchEntity':
                return None, 'absent'
            operation = getattr(error, 'operation_name', 'ExecutionRole')
            AWSFacadeUtils.record_listing_failure('lambda', error, f'Iam.{operation}', region)
            return None, 'failed'
