"""The parameter groups of Redshift in a Region with their parameters."""
from piarun.providers.aws import AWSCompositeResources, get_non_provider_id
from piarun.providers.aws.resources.listed import ListedInRegion, picked


class ClusterParameters(ListedInRegion):
    def __init__(self, facade, region: str, parameter_group_name: str):
        super().__init__(facade, region)
        self.group = parameter_group_name

    async def fetch_all(self):
        reading = self.facade.redshift.get_cluster_parameters(self.region, self.group)
        await self._keep(reading, self._parse_parameter)

    def _parse_parameter(self, raw_parameter):
        return raw_parameter['ParameterName'], {
            'value': raw_parameter['ParameterValue'], 'source': raw_parameter['Source']}


def _made_by_aws(name, description):
    # Anybody can write one of the two texts, so only both together are a sign of AWS.
    return 'Default parameter group for' in (description or '') and 'default.' in name


class ClusterParameterGroups(ListedInRegion, AWSCompositeResources):
    _children = [(ClusterParameters, 'parameters')]

    async def fetch_all(self):
        await self._keep(self.facade.redshift.get_cluster_parameter_groups(self.region), self._parse_parameter_group)
        await self._fetch_children_of_all_resources(resources=self, scopes={
            key: {'region': self.region, 'parameter_group_name': group['name']} for key, group in self.items()})

    def _parse_parameter_group(self, raw_group):
        group = picked(raw_group, name='ParameterGroupName', family='ParameterGroupFamily', description='Description', tags='Tags')
        name = group['name']
        group['id'] = get_non_provider_id(name)
        group['arn'] = self._arn('redshift', self.facade.owner_id, 'parametergroup', name)
        group['is_default'] = _made_by_aws(name, group['description'])
        return group['id'], group
