"""The CloudWatch alarms of a Region."""
from piarun.providers.aws import get_non_provider_id
from piarun.providers.aws.resources.cloudwatch.alarm_actions import monitoring_action_status
from piarun.providers.aws.resources.listed import ListedInRegion, renamed

# They change all the time, so two reports of the same settings would differ.
VOLATILE = ('AlarmConfigurationUpdatedTimestamp', 'StateReason', 'StateReasonData', 'StateUpdatedTimestamp')


class Alarms(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.cloudwatch.get_alarms(self.region), self._parse_alarm)

    def _parse_alarm(self, raw_alarm):
        settings = {name: value for name, value in raw_alarm.items() if name not in VOLATILE}
        alarm = renamed(settings, arn='AlarmArn', name='AlarmName')
        alarm.update(arn=raw_alarm['AlarmArn'], name=raw_alarm['AlarmName'],
                     monitoring_action_status=monitoring_action_status(raw_alarm))
        return get_non_provider_id(alarm['arn']), alarm
