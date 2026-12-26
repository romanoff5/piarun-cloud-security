"""What a Region does with new volumes and instances."""
from piarun.providers.aws import RegionResources
from piarun.providers.aws.resources.ec2.metadata_service import account_imds


class RegionalSettings(RegionResources):
    async def fetch_all(self):
        """One entry. A setting without an answer is None."""
        ec2, settings = self.facade.ec2, self.setdefault(0, {})
        encryption = await ec2.get_ebs_encryption(self.region) or {}
        settings['ebs_encryption_default'] = encryption.get('EbsEncryptionByDefault')
        key = await ec2.get_ebs_default_encryption_key(self.region) or {}
        settings['ebs_default_encryption_key_id'] = key.get('KmsKeyId')
        settings.update(await account_imds(ec2, self.region))
