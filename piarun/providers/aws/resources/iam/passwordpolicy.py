"""The password policy of an account."""
from piarun.providers.aws import AWSResources

# What AWS does in an account without a password policy of its own. It also asks for three of the four kinds of characters, but
# for none in particular: https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_passwords_account-policy.html
ABSENT = {
    'collection_status': 'absent', 'MinimumPasswordLength': 8,
    **dict.fromkeys(('RequireUppercaseCharacters', 'RequireLowercaseCharacters', 'RequireNumbers', 'RequireSymbols',
                     'PasswordReusePrevention', 'ExpirePasswords'), False)}


class PasswordPolicy(AWSResources):
    """The settings themselves, and not a list of resources."""

    async def fetch_all(self):
        self.update(_described(await self.facade.iam.get_password_policy()))


def _described(policy):
    """The policy as rules expect it: the number of remembered passwords has a field of its own."""
    if policy is None:
        return ABSENT
    if policy.get('collection_status') == 'failed':
        return policy
    remembered = policy.get('PasswordReusePrevention')
    described = {**policy, 'collection_status': 'success', 'PasswordReusePrevention': remembered is not None}
    if remembered is not None:
        described['PreviousPasswordPrevented'] = remembered
    if policy.get('MaxPasswordAge'):
        described['ExpirePasswords'] = True
    return described
