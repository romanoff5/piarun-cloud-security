from ScoutSuite.core.console import print_exception
from ScoutSuite.bridge.aws_base import AWSBaseFacade, AWSFacadeUtils, map_concurrently, run_concurrently


class CodeBuild(AWSBaseFacade):
    async def get_projects(self, region: str):
        try:
            # Paginated: a single ListProjects call returns at most 100 names.
            projects = await AWSFacadeUtils.get_all_pages('codebuild', region, self.session, 'list_projects', 'projects')
        except Exception as e:
            AWSFacadeUtils.record_listing_failure('codebuild', e, 'ListProjects', region=region)
            print_exception(f'Failed to get CodeBuild projects: {e}')
            return []
        else:
            if not projects:
                return []
            return await map_concurrently(self._get_project_details, projects, region=region)
        
    async def _get_project_details(self, project: str, region: str):
        codebuild_client = AWSFacadeUtils.get_client('codebuild', self.session, region)
        try:
            project_details = await run_concurrently(lambda: codebuild_client.batch_get_projects(names=[project]))
        except Exception as e:
            AWSFacadeUtils.record_listing_failure('codebuild', e, 'BatchGetProjects', region=region)
            print_exception(f'Failed to get CodeBuild project details: {e}')
            return {'projects': [{'name': project, 'details_collection_status': 'failed'}]}  # X-45
        else:
            project_details.pop('ResponseMetadata', None)
            project_details.pop('projectsNotFound', None)
            return project_details
