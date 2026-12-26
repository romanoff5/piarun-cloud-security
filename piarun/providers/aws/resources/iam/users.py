"""The users of an account."""
from piarun.providers.aws.resources.iam.listed import IAMList

RENAMED = (('UserId', 'id'), ('UserName', 'name'), ('Arn', 'arn'))


def _key_review(keys):
    """Standalone visibility check: an active key needs review regardless of age.

    ListAccessKeys failures omit AccessKeys and must remain UNKNOWN.
    """
    if not isinstance(keys, list) or not all(
            isinstance(key, dict) and key.get('Status') in ('Active', 'Inactive') for key in keys):
        return 'unknown'
    return 'active' if any(key['Status'] == 'Active' for key in keys) else 'none'


class Users(IAMList):
    async def fetch_all(self):
        await self._keep(self.facade.iam.get_users(), self._parse_user)

    def _parse_user(self, raw_user):
        user = {**raw_user, 'persistent_key_review_status': _key_review(raw_user.get('AccessKeys'))}
        user.update({target: user.pop(source) for source, target in RENAMED})
        if user['tags']['Tags']:
            user['Tags'] = user['tags']['Tags']
        return user['id'], user
