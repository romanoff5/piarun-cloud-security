"""Read-only configuration of SageMaker AI notebook instances, Studio domains and models."""
from ScoutSuite.providers.aws.facade.listing import ListingFacade
from ScoutSuite.providers.aws.facade.utils import AWSFacadeUtils
from ScoutSuite.providers.aws.resources.secret_detection import detect_in_variables
from ScoutSuite.providers.utils import map_concurrently


class SageMakerFacade(ListingFacade):
    SCOPE = 'sagemaker'

    async def get_notebooks(self, region):
        client = AWSFacadeUtils.get_client('sagemaker', self.session, region)
        rows = await self._pages(client, region, 'list_notebook_instances', 'NotebookInstances')
        await map_concurrently(self._describe, rows, region=region, client=client,
                               method='describe_notebook_instance', name='NotebookInstanceName')
        return rows

    async def get_domains(self, region):
        client = AWSFacadeUtils.get_client('sagemaker', self.session, region)
        rows = await self._pages(client, region, 'list_domains', 'Domains')
        await map_concurrently(self._describe, rows, region=region, client=client, method='describe_domain', name='DomainId')
        return rows

    async def get_models(self, region):
        client = AWSFacadeUtils.get_client('sagemaker', self.session, region)
        rows = await self._pages(client, region, 'list_models', 'Models')
        await map_concurrently(self._describe, rows, region=region, client=client, method='describe_model', name='ModelName')
        for row in rows:
            row['_containers'] = self._containers(row['_details'] or {})
        return rows

    async def _describe(self, row, region, client, method, name):
        row['_details'] = await self._read(client, region, method, **{name: row[name]})

    @staticmethod
    def _containers(details):
        """Containers without the values of their environment variables, which do not leave this module."""
        containers = [details.pop('PrimaryContainer', None), *(details.pop('Containers', None) or [])]
        return [{
            'image': container.get('Image'), 'model_data_url': container.get('ModelDataUrl'),
            'model_package': container.get('ModelPackageName'),
            'variable_names': sorted(container.get('Environment') or {}),
            'secret_detections': detect_in_variables((container.get('Environment') or {}).items()),
        } for container in containers if container]
