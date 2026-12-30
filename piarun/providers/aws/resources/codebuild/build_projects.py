"""The build projects of a Region."""
from piarun.providers.aws.resources.listed import ListedInRegion, picked


class BuildProjects(ListedInRegion):
    TELLS_IF_INCOMPLETE = True

    async def fetch_all(self):
        await self._keep(self.facade.codebuild.get_projects(self.region), self._parse_project)

    def _parse_project(self, raw_project):
        project = picked(raw_project, id='arn', arn='arn', name='name')
        if 'details_collection_status' in raw_project:
            # Nothing but the name is known. The ARN keeps the project under the same ID as in a complete report.
            arn = self._arn('codebuild', self.facade.owner_id, 'project', project['name'])
            project.update(id=arn, arn=arn, details_collection_status=raw_project['details_collection_status'])
        network = raw_project.get('vpcConfig')
        if network is not None:
            project.update(picked(network, vpc='vpcId', subnets='subnets', security_groups='securityGroupIds'))
        return project['id'], project
