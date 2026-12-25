import re

from ScoutSuite.providers.aws.resources.base import AWSResources


def without_credentials(url):
    """A repository URL without a user name, password or token."""
    return re.sub(r'(?<=://)[^/@]*@', '', url) if url else url


class Notebooks(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.sagemaker.get_notebooks(self.region):
            self[raw['NotebookInstanceName']] = self._parse_notebook(raw)

    def _parse_notebook(self, raw):
        details = raw['_details'] or {}
        switch = {'Enabled': 'enabled', 'Disabled': 'disabled'}
        imds = (details.get('InstanceMetadataServiceConfiguration') or {}).get('MinimumInstanceMetadataServiceVersion')
        return {
            'id': raw['NotebookInstanceName'], 'name': raw['NotebookInstanceName'], 'arn': raw['NotebookInstanceArn'],
            'region': self.region, 'created': str(raw.get('CreationTime') or ''),
            'configuration_status': 'failed' if raw['_details'] is None else 'complete',
            'status': raw.get('NotebookInstanceStatus'), 'instance_type': raw.get('InstanceType'),
            'platform': details.get('PlatformIdentifier'), 'role_arn': details.get('RoleArn'),
            'subnet_id': details.get('SubnetId'), 'security_group_ids': details.get('SecurityGroups') or [],
            'direct_internet_access': switch.get(details.get('DirectInternetAccess'), 'unknown'),
            'root_access': switch.get(details.get('RootAccess'), 'unknown'),
            'minimum_imds_version': imds,
            'imds_v1': {'1': 'allowed', '2': 'denied'}.get(imds, 'unknown'),
            'kms_key_id': details.get('KmsKeyId'),
            'lifecycle_configuration': raw.get('NotebookInstanceLifecycleConfigName'),
            'code_repositories': [without_credentials(url) for url in (
                raw.get('DefaultCodeRepository'), *(raw.get('AdditionalCodeRepositories') or [])) if url],
        }
