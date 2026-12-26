"""What a Region does with new volumes and instances."""
from piarun.providers.aws import RegionResources
from piarun.providers.aws.resources.ec2.metadata_service import account_imds


class RegionalSettings(RegionResources):
    async def fetch_all(self):
        """One entry. A setting without an answer is an error, and those before it stay."""
        ec2, settings = self.facade.ec2, self.setdefault(0, {})
        settings['ebs_encryption_default'] = (await ec2.get_ebs_encryption(self.region))['EbsEncryptionByDefault']
        settings['ebs_default_encryption_key_id'] = (await ec2.get_ebs_default_encryption_key(self.region))['KmsKeyId']
        settings.update(await account_imds(ec2, self.region))
