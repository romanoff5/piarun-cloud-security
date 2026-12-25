from ScoutSuite.providers.aws.resources.base import AWSResources
from ScoutSuite.providers.aws.resources.secret_detection import DETECTOR_VERSION


class Models(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.sagemaker.get_models(self.region):
            self[raw['ModelName']] = self._parse_model(raw)

    def _parse_model(self, raw):
        failed, details, containers = raw['_details'] is None, raw['_details'] or {}, raw['_containers']
        vpc = details.get('VpcConfig') or {}
        isolated = details.get('EnableNetworkIsolation') is True
        return {
            'id': raw['ModelName'], 'name': raw['ModelName'], 'arn': raw['ModelArn'], 'region': self.region,
            'created': str(raw.get('CreationTime') or ''), 'configuration_status': 'failed' if failed else 'complete',
            'execution_role_arn': details.get('ExecutionRoleArn'), 'network_isolation': isolated,
            'subnet_ids': vpc.get('Subnets') or [], 'security_group_ids': vpc.get('SecurityGroupIds') or [],
            'network_status': 'unknown' if failed else 'isolated' if isolated else 'vpc' if vpc.get('Subnets') else 'open',
            'containers': containers, 'secret_detector_version': DETECTOR_VERSION,
            'environment_secret_status': 'unknown' if failed else
            'detected' if any(container['secret_detections'] for container in containers) else 'none',
        }
