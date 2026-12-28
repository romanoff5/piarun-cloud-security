"""The rules of AWS Config in a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, picked


class Rules(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.config.get_rules(self.region), self._parse_rule)

    def _parse_rule(self, raw_rule):
        rule = picked(
            raw_rule, id='ConfigRuleId', arn='ConfigRuleArn', name='ConfigRuleName', state='ConfigRuleState',
            description='Description', scope='Scope', source='Source', input_parameters='InputParameters',
            maximum_execution_frequency='MaximumExecutionFrequency')
        return get_non_provider_id(rule['name']), rule
