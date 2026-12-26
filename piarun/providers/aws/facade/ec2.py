"""The facade of EC2, which also answers for VPC."""
from piarun.providers.aws.facade.ec2_disks import EC2DisksFacade
from piarun.providers.aws.facade.ec2_network import EC2NetworkFacade


class EC2Facade(EC2DisksFacade, EC2NetworkFacade):
    """Its methods are in the modules by subject. `owner_id` is the account whose images and snapshots are read."""
