"""The user data of an instance, for the search for secrets."""
from piarun.providers.aws import AWSFacadeUtils, report_failure, run_concurrently
from piarun.providers.aws.facade.ec2_account import EC2AccountFacade
from piarun.providers.aws.facade.user_data_text import is_readable, text_of


class EC2UserDataFacade(EC2AccountFacade):
    async def get_instance_user_data_evidence(self, region: str, instance_id: str):
        """Return (status, text) where status is absent, present, unknown or undecodable.

        Content that is not readable is undecodable, but it can hold a script, so its text is returned too.

        The text is used for in-memory secret detection only and is not stored in
        the report (RC9).
        """
        client = self._client(region)
        if client is None:
            return 'unknown', None
        try:
            response = await run_concurrently(
                lambda: client.describe_instance_attribute(Attribute='userData', InstanceId=instance_id))
        except Exception as e:
            AWSFacadeUtils.record_listing_failure('ec2', e, 'DescribeInstanceAttributeUserData')
            report_failure(f'Failed to describe EC2 instance attributes: {e}')
            return 'unknown', None
        value = (response.get('UserData') or {}).get('Value') if isinstance(response, dict) else None
        if not value:
            return 'absent', None
        try:
            text = text_of(value)
            return 'present' if is_readable(text) else 'undecodable', text
        except Exception as e:
            report_failure(f'Unable to decode EC2 instance user data: {e}')
            return 'undecodable', None
