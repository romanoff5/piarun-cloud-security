"""Backup plan schedules and retention lifecycle evidence (read-only)."""
from piarun.providers.run_context import get_current_run_context
from piarun.providers.aws import get_non_provider_id, RegionResources


class Plans(RegionResources):
    async def fetch_all(self):
        for raw in await self.facade.backup.get_plans(self.region):
            arn = raw.get('arn') if isinstance(raw, dict) else None
            if not isinstance(arn, str) or not arn.startswith('arn:'):
                ctx = get_current_run_context()
                if ctx is not None:
                    ctx.record_collection_issue('partial', 'backup', 'InvalidPlanRecord')
                continue
            key = get_non_provider_id(arn)
            if key in self:
                ctx = get_current_run_context()
                if ctx is not None:
                    ctx.record_collection_issue('partial', 'backup', 'DuplicatePlanRecord')
                continue
            self[key] = {
                'id': key, 'name': raw.get('name'),
                'backup_plan_id': raw.get('plan_id'), 'backup_plan_arn': arn,
                'region': self.region, 'version_id': raw.get('version_id'),
                'creation_date': raw.get('creation_date'),
                'last_execution_date': raw.get('last_execution_date'),
                'creator_request_id': raw.get('creator_request_id'),
                'selection_count': len(raw.get('selections', [])),
                'selections': raw.get('selections', []),
                'selection_collection_complete': raw.get('selection_collection_complete', False),
                'rule_count': len(raw.get('rules', [])),
                'rules': raw.get('rules', []),
                'advanced_backup_settings': raw.get('advanced_backup_settings', []),
            }
