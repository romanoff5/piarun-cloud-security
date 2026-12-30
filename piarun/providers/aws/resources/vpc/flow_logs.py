"""The flow logs of a Region."""
from piarun.providers.aws import AWSFacadeUtils
from piarun.providers.aws.resources.listed import ListedInRegion, picked


class FlowLogs(ListedInRegion):
    async def fetch_all(self):
        logs = await self.facade.ec2.get_flow_logs(self.region)
        AWSFacadeUtils.record_incomplete('vpc', logs, 'DescribeFlowLogs', self.region)
        await self._add_entries(logs, self._parse_log)

    def _parse_log(self, raw):
        log = picked(
            raw, id='FlowLogId', name='FlowLogId', creation_time='CreationTime',
            deliver_logs_error_message='DeliverLogsErrorMessage', deliver_logs_status='DeliverLogsStatus',
            flow_log_status='FlowLogStatus', resource_id='ResourceId', traffic_type='TrafficType',
            log_destination_type='LogDestinationType', log_destination='LogDestination', log_format='LogFormat', tags='Tags',
            deliver_logs_permission_arn='DeliverLogsPermissionArn', deliver_cross_account_role='DeliverCrossAccountRole',
            max_aggregation_interval='MaxAggregationInterval')
        log['arn'] = self._arn('vpc', '', 'flow-log', log['id'])
        return log['id'], log
