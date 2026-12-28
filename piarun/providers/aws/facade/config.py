"""AWS Config: its rules, and the recorders with their status."""
from piarun.providers.aws import AWSFacadeUtils, report_failure
from piarun.providers.aws.facade.config_recorders import ConfigRecordersFacade


class ConfigFacade(ConfigRecordersFacade):
    async def get_rules(self, region: str) -> list:
        """The rules. An empty list after a failure, which has a gap and a message."""
        reading = AWSFacadeUtils.get_all_pages('config', region, self.session, 'describe_config_rules', 'ConfigRules')
        try:
            return await reading
        except Exception as error:
            self._issue('ConfigRules')
            report_failure(f'DescribeConfigRules failed in {region}: {type(error).__name__}: {error}')
            return []
