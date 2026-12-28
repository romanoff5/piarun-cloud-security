"""Configuration recorders of AWS Config with their status."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, report_failure, run_concurrently
from piarun.providers.aws.facade.pagination import PaginationError, collect_token_pages
from piarun.providers.run_context import get_current_run_context


class ConfigRecordersFacade(AWSBaseFacade):
    @staticmethod
    def _issue(reason):
        context = get_current_run_context()
        if context is not None:
            context.record_collection_issue('partial', 'config', reason)

    async def get_recorders(self, region):
        statuses = self.__dict__.setdefault('recorder_inventory_status', {})
        statuses[region] = 'failed'
        client = AWSFacadeUtils.get_client('config', self.session, region)
        if client is None:
            self._issue('RecorderClient')
            return []
        recorders, complete = await self._find_recorders(client)
        if complete:
            statuses[region] = 'complete'
        elif recorders:
            statuses[region] = 'partial'
        return await self._attach_statuses(client, recorders)

    async def _find_recorders(self, client):
        """(recorders, whether these are all of the Region)"""
        try:
            summaries = await collect_token_pages(
                client.list_configuration_recorders,
                items_path=('ConfigurationRecorderSummaries',),
                input_token='NextToken', output_token=('NextToken',),
                first_kwargs={'MaxResults': 20}, scope='config'
            )
        except PaginationError as error:
            if not error.items:
                return await self._customer_managed(client), False
            recorders, _ = await self._described(client, error.items)
            return recorders, False
        return await self._described(client, summaries)

    async def _customer_managed(self, client):
        # Preserve older customer-managed scans, but flag
        # service-linked coverage as unverified.
        try:
            recorders = (await run_concurrently(
                client.describe_configuration_recorders
            )).get('ConfigurationRecorders', [])
        except Exception:
            report_failure('Unable to describe Config recorders')
            return []
        self._issue('RecorderInventoryPartial')
        return recorders

    async def _described(self, client, summaries):
        """(recorders of the summaries, whether each one could be read)"""
        recorders, complete = [], True
        for summary in summaries:
            arn = summary.get('arn') if isinstance(summary, dict) else None
            if not arn:
                self._issue('RecorderSummaryMalformed')
                complete = False
                continue
            try:
                result = await run_concurrently(
                    lambda arn=arn: client.describe_configuration_recorders(Arn=arn))
                recorders.extend(result.get('ConfigurationRecorders', []))
            except Exception:
                self._issue('RecorderDescribe')
                complete = False
                report_failure('Unable to describe Config recorder')
        return recorders, complete

    async def _attach_statuses(self, client, recorders):
        for recorder in recorders:
            arn, name = recorder.get('arn'), recorder.get('name')
            kwargs = {'Arn': arn} if arn else (
                {'ConfigurationRecorderNames': [name]} if name else {}
            )
            try:
                result = await run_concurrently(
                    lambda kwargs=kwargs: client.describe_configuration_recorder_status(
                        **kwargs))
                statuses = result.get('ConfigurationRecordersStatus', [])
                status = next((
                    s for s in statuses if (arn and s.get('arn') == arn)
                    or (name and s.get('name') == name)
                ), None)
            except Exception:
                status = None
                report_failure('Unable to retrieve Config recorder status')
            recorder['ConfigurationRecordersStatus'] = status
            if status is None:
                self._issue('RecorderStatusUnavailable')
        return recorders
