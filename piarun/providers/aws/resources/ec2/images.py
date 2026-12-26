"""The machine images that belong to the account."""
from piarun.providers.aws.resources.listed import ListedInRegion, picked


class Images(ListedInRegion):
    async def fetch_all(self):
        await self._keep(self.facade.ec2.get_images(self.region), self._parse_image)

    def _parse_image(self, raw):
        image = {**raw, **picked(raw, id='ImageId', name='Name')}
        image['arn'] = self._arn('ec2', raw.get('OwnerId'), 'amazon-machine-image', image['id'])
        return image['id'], image
