from ScoutSuite.providers.aws.resources.base import AWSResources


class Domains(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.sagemaker.get_domains(self.region):
            self[raw['DomainId']] = self._parse_domain(raw)

    def _parse_domain(self, raw):
        details = raw['_details'] or {}
        settings = details.get('DefaultUserSettings') or {}
        return {
            'id': raw['DomainId'], 'name': raw.get('DomainName') or raw['DomainId'], 'arn': raw['DomainArn'],
            'region': self.region, 'status': raw.get('Status'), 'created': str(raw.get('CreationTime') or ''),
            'configuration_status': 'failed' if raw['_details'] is None else 'complete',
            'authentication_mode': details.get('AuthMode'), 'network_access_type': details.get('AppNetworkAccessType'),
            'internet_access': {'PublicInternetOnly': 'direct', 'VpcOnly': 'vpc_only'}.get(
                details.get('AppNetworkAccessType'), 'unknown'),
            'vpc_id': details.get('VpcId'), 'subnet_ids': details.get('SubnetIds') or [],
            'execution_role_arn': settings.get('ExecutionRole'), 'security_group_ids': settings.get('SecurityGroups') or [],
            'notebook_output_sharing': (settings.get('SharingSettings') or {}).get('NotebookOutputOption'),
            'kms_key_id': details.get('KmsKeyId') or details.get('HomeEfsFileSystemKmsKeyId'),
        }
