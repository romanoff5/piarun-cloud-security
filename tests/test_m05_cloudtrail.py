"""M05-D CloudTrail selectors, home regions and UTC freshness (offline)."""
import asyncio
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import Mock, patch

from botocore.exceptions import ClientError
from botocore.session import get_session

from ScoutSuite.core.run_context import RunContext
from piarun.providers.aws.facade.cloudtrail import CloudTrailFacade
from ScoutSuite.bridge.aws_base import AWSFacadeUtils
from piarun.providers.aws.resources.cloudtrail.event_logging import data_logging_status
from piarun.providers.aws.resources.cloudtrail.trails import Trails


class TestCloudTrailSelectors(TestCase):
    def test_model_has_both_selector_families(self):
        op = get_session().get_service_model('cloudtrail').operation_model(
            'GetEventSelectors'
        )
        self.assertIn('TrailName', op.input_shape.members)
        self.assertTrue({'EventSelectors', 'AdvancedEventSelectors'} <=
                        set(op.output_shape.members))

    def test_reads_home_region_and_preserves_advanced(self):
        async def scenario():
            facade = CloudTrailFacade.__new__(CloudTrailFacade)
            facade.session = Mock()
            client = Mock()
            client.get_event_selectors.return_value = {
                'AdvancedEventSelectors': [{
                    'Name': 'all-data',
                    'FieldSelectors': [
                        {'Field': 'eventCategory', 'Equals': ['Data']},
                        {'Field': 'resources.type', 'Equals': ['AWS::S3::Object']}
                    ]
                }]
            }
            trail = {
                'TrailARN': 'arn:aws:cloudtrail:us-east-1:123:trail/test',
                'HomeRegion': 'us-east-1', 'IsOrganizationTrail': True
            }
            with patch.object(AWSFacadeUtils, 'get_client', return_value=client) as get_client:
                await facade._get_and_set_selectors(trail, 'eu-west-1')
            self.assertEqual(get_client.call_args.args[2], 'us-east-1')
            self.assertEqual(client.get_event_selectors.call_args.kwargs['TrailName'],
                             trail['TrailARN'])
            self.assertEqual(trail['EventSelectors'], [])
            self.assertEqual(len(trail['AdvancedEventSelectors']), 1)
            self.assertEqual(trail['selector_collection_status'], 'success')
        asyncio.run(scenario())

    def test_multiple_basic_selectors_are_or_aggregated(self):
        trails = Trails.__new__(Trails)
        trails.region = 'us-east-1'
        now = datetime.now(timezone.utc)
        raw = {
            'Name': 'trail1', 'S3BucketName': 'logs-bucket',
            'TrailARN': 'arn:aws:cloudtrail:us-east-1:123:trail/trail1',
            'HomeRegion': 'us-east-1', 'IsLogging': True,
            'LatestCloudWatchLogsDeliveryTime': now - timedelta(hours=1),
            'EventSelectors': [
                {'IncludeManagementEvents': True, 'DataResources': []},
                {'IncludeManagementEvents': False, 'DataResources': [{
                    'Type': 'AWS::S3::Object', 'Values': ['arn:aws:s3']
                }]}
            ]
        }
        _key, result = trails._parse_trail(raw)
        self.assertTrue(result['ManagementEventsEnabled'])
        self.assertTrue(result['DataEventsEnabled'])
        self.assertTrue(result['wildcard_data_logging'])

    def test_advanced_data_selectors_preserved_in_resource(self):
        trails = Trails.__new__(Trails)
        trails.region = 'us-east-1'
        raw = {
            'Name': 'trail2', 'S3BucketName': 'logs',
            'IsLogging': True,
            'TrailARN': 'arn:aws:cloudtrail:us-east-1:123:trail/trail2',
            'HomeRegion': 'us-east-1',
            'LatestCloudWatchLogsDeliveryTime': datetime.now(timezone.utc),
            'AdvancedEventSelectors': [{
                'FieldSelectors': [
                    {'Field': 'eventCategory', 'Equals': ['Data']},
                    {'Field': 'resources.type', 'Equals': ['AWS::S3::Object']}
                ]
            }]
        }
        _key, result = trails._parse_trail(raw)
        self.assertTrue(result['DataEventsEnabled'])
        self.assertFalse(result['ManagementEventsEnabled'])
        self.assertTrue(result['wildcard_data_logging'])
        self.assertEqual(len(result['AdvancedEventSelectors']), 1)

    def test_org_trail_denied_marks_unknown_not_false(self):
        async def scenario():
            ctx = RunContext('aws').setup()
            facade = CloudTrailFacade.__new__(CloudTrailFacade)
            facade.session = Mock()
            client = Mock()
            client.get_event_selectors.side_effect = ClientError(
                {'Error': {'Code': 'AccessDeniedException', 'Message': 'synthetic'}},
                'GetEventSelectors'
            )
            trail = {
                'TrailARN': 'arn:aws:cloudtrail:us-east-1:123:trail/org',
                'HomeRegion': 'us-east-1', 'IsOrganizationTrail': True
            }
            try:
                with patch.object(AWSFacadeUtils, 'get_client', return_value=client):
                    await facade._get_and_set_selectors(trail, 'us-west-2')
                self.assertEqual(trail['selector_collection_status'], 'failed')
                self.assertEqual(ctx.collection_issues[0]['status'], 'denied')
                trails = Trails.__new__(Trails)
                trails.region = 'us-east-1'
                trail['Name'] = 'org'
                trail['S3BucketName'] = 'logs'
                _key, parsed = trails._parse_trail(trail)
                self.assertIsNone(parsed['DataEventsEnabled'])
                self.assertIsNone(parsed['wildcard_data_logging'])
            finally:
                await ctx.aclose()
        asyncio.run(scenario())

    def test_data_events_are_recorded_whenever_cloudwatch_got_its_last_copy(self):
        everything = {'IsLogging': True, 'EventSelectors': [
            {'DataResources': [{'Type': 'AWS::S3::Object', 'Values': ['arn:aws:s3']}]}]}
        now = datetime.now(timezone.utc)
        for delivered in (now, now - timedelta(days=30), None):
            self.assertTrue(data_logging_status({**everything, 'LatestCloudWatchLogsDeliveryTime': delivered}))
        self.assertFalse(data_logging_status({**everything, 'IsLogging': False}))


def test_trail_absence_rationale_does_not_claim_all_api_logs_are_absent():
    path = Path(__file__).resolve().parents[1] / (
        'ScoutSuite/providers/aws/rules/findings/cloudtrail-not-configured.json')
    definition = json.loads(path.read_text(encoding='utf-8'))
    assert definition['path'] == 'cloudtrail.regions.id'
    # A denied, failed or unknown inventory is not evidence that no trail exists.
    assert definition['conditions'] == [
        'and', ['trails_count', 'equal', '0'],
        ['trails_inventory_status', 'containNoneOf', ['denied', 'failed', 'unknown']]]
    assert 'Event History' in definition['rationale']
    assert 'organization' in definition['rationale'].lower()
    assert 'verify' in definition['remediation'].lower()
    assert 'API activity is not logged' not in definition['rationale']
