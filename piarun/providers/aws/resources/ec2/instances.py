"""The instances in a VPC."""
from piarun.providers.aws import get_keys, get_name
from piarun.providers.aws.resources.ec2.metadata_service import imds_v2_status
from piarun.providers.aws.resources.ec2.p4a_monitoring import classify_detailed_monitoring
from piarun.providers.aws.resources.ec2.user_data import user_data_evidence
from piarun.providers.aws.resources.listed import ListedInVpc

UNCHANGED = ('KeyName', 'LaunchTime', 'InstanceType', 'State', 'IamInstanceProfile', 'SubnetId', 'Tags')
OF_INTERFACE = ('Association', 'Groups', 'PrivateIpAddresses', 'SubnetId', 'Ipv6Addresses')


def _role(raw):
    """The role that the instance profile stands for."""
    profile = raw.get('IamInstanceProfile')
    if not profile:
        return {'iam_role': None}
    return {'iam_role': profile['Arn'].rpartition('/')[2], 'iam_instance_profile_id': profile['Id'],
            'iam_instance_profile_arn': profile['Arn']}


def _interfaces(raw):
    interfaces = {}
    for interface in raw['NetworkInterfaces']:
        get_keys(interface, interfaces.setdefault(interface['NetworkInterfaceId'], {}), OF_INTERFACE)
    return interfaces


class EC2Instances(ListedInVpc):
    async def fetch_all(self):
        await self._keep(self.facade.ec2.get_instances(self.region, self.vpc), self._parse_instance)

    async def _parse_instance(self, raw):
        key, monitoring = raw['InstanceId'], classify_detailed_monitoring(raw)
        instance = {
            'id': key, 'arn': self._arn('ec2', raw.get('OwnerId'), 'instance', key),
            'reservation_id': raw.get('ReservationId'),
            'availability_zone': (raw.get('Placement') or {}).get('AvailabilityZone'),
            'detailed_monitoring_status': monitoring, 'monitoring_enabled': monitoring == 'detailed',
            'metadata_options': raw.get('MetadataOptions') or {}, 'network_interfaces': _interfaces(raw), **_role(raw)}
        get_name(raw, instance, 'InstanceId')
        get_keys(raw, instance, UNCHANGED)
        instance['imds_v2_status'] = imds_v2_status(instance)
        status, text = await self.facade.ec2.get_instance_user_data_evidence(self.region, key)
        instance.update(user_data_evidence(status, text, self.facade.secret_detector))
        return key, instance
