"""SES identities with their DKIM attributes, and the policies of an identity."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, map_concurrently, report_failure, run_concurrently
from piarun.providers.aws.facade.ec2_lists import list_or_gap


def _refused(error, operation, subject, region):
    AWSFacadeUtils.record_listing_failure('ses', error, operation, region)
    report_failure(f'Failed to read {subject} in {region}: {type(error).__name__}: {error}')


class SESFacade(AWSBaseFacade):
    def _client_in(self, region):
        return AWSFacadeUtils.get_client('ses', self.session, region)

    async def get_identities(self, region: str) -> list:
        """Pairs of the name and the DKIM attributes, or None in place of them if they were not read."""
        reading = AWSFacadeUtils.get_all_pages('ses', region, self.session, 'list_identities', 'Identities')
        names = await list_or_gap(reading, region, 'list_identities', 'ses')
        return type(names)(await map_concurrently(self._with_dkim, names, region=region))  # An IncompleteList stays one.

    async def _with_dkim(self, name, region):
        try:
            client = self._client_in(region)
            answer = await run_concurrently(lambda: client.get_identity_dkim_attributes(Identities=[name]))
            return name, answer['DkimAttributes'][name]
        except Exception as error:
            _refused(error, 'GetIdentityDkimAttributes', f'the DKIM attributes of the identity {name}', region)
            return name, None

    async def get_identity_policies(self, region: str, identity_name: str) -> dict:
        """The texts of the policies by name. {} if the names were refused. If the texts are refused, the error is raised."""
        subject = f'policies of the identity {identity_name}'
        try:
            client = self._client_in(region)
            answer = await run_concurrently(lambda: client.list_identity_policies(Identity=identity_name))
            names = answer['PolicyNames']
        except Exception as error:
            _refused(error, 'IdentityPolicies', f'the names of the {subject}', region)
            return {}
        if not names:
            return {}
        try:
            answer = await run_concurrently(
                lambda: client.get_identity_policies(Identity=identity_name, PolicyNames=names))
            return answer['Policies']
        except Exception as error:
            _refused(error, 'IdentityPolicies', f'the {subject}', region)
            raise
