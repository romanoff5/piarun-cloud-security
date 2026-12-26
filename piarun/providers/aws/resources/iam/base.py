"""AWS IAM: identities, policies, and who may do what."""
from piarun.providers.aws import AWSCompositeResources, report_failure
from piarun.providers.aws.resources.iam.credentialreports import CredentialReports
from piarun.providers.aws.resources.iam.groups import Groups
from piarun.providers.aws.resources.iam.passwordpolicy import PasswordPolicy
from piarun.providers.aws.resources.iam.permissions import join_identities, permissions_of
from piarun.providers.aws.resources.iam.policies import Policies
from piarun.providers.aws.resources.iam.relationships import add_candidates, add_paths, security_contact
from piarun.providers.aws.resources.iam.roles import Roles
from piarun.providers.aws.resources.iam.users import Users


class IAM(AWSCompositeResources):
    service = 'iam'
    _children = [(CredentialReports, 'credential_reports'), (Groups, 'groups'), (Policies, 'policies'), (Users, 'users'),
                 (Roles, 'roles'), (PasswordPolicy, 'password_policy')]

    async def fetch_all(self, *, partition_name='aws', **_):
        """IAM is the same in every Region, so the choice of Regions does not matter."""
        await self._fetch_children(self)
        self['password_policy_count'] = 0  # The policy is no resource to count.
        self['security_contacts'] = {'security': await security_contact(self.facade.iam, partition_name)}

    async def finalize(self):
        """Join what was collected. To be called once, after all services were read."""
        self['permissions'] = {}  # Other services read it, also if the rest fails.
        try:
            join_identities(self)
            self['permissions'] = permissions_of(self)
        except Exception as error:
            report_failure(f'The permissions of IAM are incomplete: {type(error).__name__}: {error}')
        add_candidates(self)
        await add_paths(self, self.facade.iam, getattr(self.facade, 'partition', None) or 'aws')
