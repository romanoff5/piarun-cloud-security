"""The tags of an EFS file system."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, report_failure
from piarun.providers.aws.facade.pagination import collect_token_pages, PaginationError


class EFSTagsFacade(AWSBaseFacade):
    async def _get_and_set_tags(self, file_system: dict, region: str):
        asked = AWSFacadeUtils.get_client('efs', self.session, region)
        if asked is None:
            return
        try:
            file_system['Tags'] = await collect_token_pages(
                asked.list_tags_for_resource,
                items_path=('Tags',),
                input_token='NextToken',
                output_token=('NextToken',),
                first_kwargs={
                    'ResourceId': file_system['FileSystemId'],
                    'MaxResults': 100
                },
                scope='efs'
            )
        except PaginationError as error:
            # Preserve any successfully fetched tags and an incomplete status.
            file_system['Tags'] = error.items
            report_failure('Unable to list complete EFS tags '
                            f'({error.reason_code})')
