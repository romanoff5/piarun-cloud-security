"""The policies of an SES identity: who else may send in its name."""
import json

from piarun.providers.aws import normalize_policy_statements
from piarun.providers.aws.resources.listed import ListedInRegion


class IdentityPolicies(ListedInRegion):
    TELLS_IF_INCOMPLETE = True

    def __init__(self, facade, region: str, identity_name: str):
        super().__init__(facade, region)
        self.identity_name = identity_name

    async def fetch_all(self):
        texts = await self.facade.ses.get_identity_policies(self.region, self.identity_name)
        if texts is None:
            self.incomplete = True
            return
        await self._add_entries(texts.items(), self._parse_policy)

    def _parse_policy(self, raw_policy):
        name, text = raw_policy
        policy = normalize_policy_statements(json.loads(text))
        policy['arn'] = self._arn('ses', '', 'identity-policy', name)  # Existing reports have no account here.
        return name, policy
