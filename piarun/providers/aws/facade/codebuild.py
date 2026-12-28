"""CodeBuild projects with their settings."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, map_concurrently, report_failure, run_concurrently
from piarun.providers.aws.facade.ec2_lists import list_or_gap


class CodeBuildFacade(AWSBaseFacade):
    async def get_projects(self, region: str) -> list:
        """The projects in the order of their names in AWS. One without its details has `details_collection_status`."""
        reading = AWSFacadeUtils.get_all_pages('codebuild', region, self.session, 'list_projects', 'projects')
        names = await list_or_gap(reading, region, 'list_projects', 'codebuild')
        answers = await map_concurrently(self._get_project_details, names, region=region)
        return type(names)(project for answer in answers for project in answer['projects'])  # An IncompleteList stays one.

    async def _get_project_details(self, name, region):
        """The answer of AWS for one name. Its list is empty if the project was deleted meanwhile."""
        try:
            client = AWSFacadeUtils.get_client('codebuild', self.session, region)
            return await run_concurrently(lambda: client.batch_get_projects(names=[name]))
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('codebuild', error, 'BatchGetProjects', region)
            report_failure(f'Failed to read the project {name} in {region}: {type(error).__name__}: {error}')
            return {'projects': [{'name': name, 'details_collection_status': 'failed'}]}
