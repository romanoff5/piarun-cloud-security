"""Answers of the EC2 API for networks, instances and disks that are described by plain data."""
import base64

from tests.contract.aws_account import ACCOUNT, OTHER_ACCOUNT, days_ago


ANYWHERE, ANYWHERE_V6, INSIDE = '0.0.0.0/0', '::/0', '10.0.0.0/16'


def permission(protocol, first=None, last=None, source=INSIDE):
    """One permission of a security group. The source is a network, or the ID of a security group."""
    ports = {} if first is None else {'FromPort': first, 'ToPort': first if last is None else last}
    networks = {'IpRanges': [], 'Ipv6Ranges': [], 'UserIdGroupPairs': [], 'PrefixListIds': []}
    if source.startswith('sg-'):
        networks['UserIdGroupPairs'] = [{'GroupId': source, 'UserId': ACCOUNT}]
    elif ':' in source:
        networks['Ipv6Ranges'] = [{'CidrIpv6': source}]
    else:
        networks['IpRanges'] = [{'CidrIp': source}]
    return {'IpProtocol': protocol, **ports, **networks}


def security_group(group_id, incoming, vpc='vpc-1', name=None, outgoing=(permission('-1', source=ANYWHERE),)):
    return {'GroupId': group_id, 'GroupName': name or group_id, 'Description': 'synthetic', 'OwnerId': ACCOUNT, 'VpcId': vpc,
            'IpPermissions': list(incoming), 'IpPermissionsEgress': list(outgoing)}


def acl_entry(egress, number, action, port=None):
    """A rule for all traffic, or for one TCP port."""
    traffic = {'Protocol': '6', 'PortRange': {'From': port, 'To': port}} if port else {'Protocol': '-1'}
    return {'RuleNumber': number, 'RuleAction': action, 'Egress': egress, 'CidrBlock': ANYWHERE, **traffic}


def network_acl(acl_id, subnets, *rules, default=False):
    """An ACL with the same rules in both directions. AWS adds the last rule, which denies the rest."""
    entries = [acl_entry(egress, *rule) for egress in (False, True) for rule in (*rules, (32767, 'deny'))]
    return {'NetworkAclId': acl_id, 'VpcId': 'vpc-1', 'IsDefault': default, 'OwnerId': ACCOUNT, 'Tags': [], 'Entries': entries,
            'Associations': [{'NetworkAclAssociationId': 'a-' + subnet, 'NetworkAclId': acl_id, 'SubnetId': subnet}
                             for subnet in subnets]}


def subnet(subnet_id):
    return {'SubnetId': subnet_id, 'SubnetArn': f'arn:aws:ec2:eu-west-1:{ACCOUNT}:subnet/{subnet_id}', 'VpcId': 'vpc-1',
            'CidrBlock': '10.0.1.0/24', 'State': 'available', 'OwnerId': ACCOUNT,
            'AvailabilityZone': 'eu-west-1a', 'MapPublicIpOnLaunch': False, 'Ipv6CidrBlockAssociationSet': []}


def interface(group):
    """A network interface, which makes its security group a used one."""
    return {'NetworkInterfaceId': 'eni-' + group['GroupId'], 'VpcId': group['VpcId'], 'SubnetId': 'subnet-1',
            'Description': 'synthetic', 'InterfaceType': 'interface', 'Status': 'in-use', 'OwnerId': ACCOUNT,
            'PrivateIpAddress': '10.0.1.5', 'PrivateIpAddresses': [], 'Ipv6Addresses': [],
            'Groups': [{'GroupId': group['GroupId'], 'GroupName': group['GroupName']}]}


def instance(instance_id):
    return {'InstanceId': instance_id, 'ImageId': 'ami-own', 'InstanceType': 't3.micro', 'LaunchTime': days_ago(5),
            'State': {'Name': 'running'}, 'Monitoring': {'State': 'disabled'}, 'VpcId': 'vpc-1', 'SubnetId': 'subnet-1',
            'SecurityGroups': [], 'NetworkInterfaces': []}


def image(image_id, public):
    return {'ImageId': image_id, 'Name': image_id, 'OwnerId': ACCOUNT, 'Public': public, 'State': 'available',
            'BlockDeviceMappings': []}


def volume(volume_id, encrypted):
    return {'VolumeId': volume_id, 'Encrypted': encrypted, 'State': 'available', 'Size': 8, 'Attachments': [],
            'CreateTime': days_ago(5), 'AvailabilityZone': 'eu-west-1a', 'VolumeType': 'gp3'}


def snapshot(snapshot_id, encrypted):
    return {'SnapshotId': snapshot_id, 'VolumeId': 'vol-own', 'Encrypted': encrypted, 'State': 'completed',
            'StartTime': days_ago(5), 'OwnerId': ACCOUNT, 'VolumeSize': 8, 'Description': 'synthetic', 'Progress': '100%'}


def peering(connection_id, destination):
    """A connection to a VPC of another account, and the route table that uses it."""
    own = {'VpcId': 'vpc-1', 'OwnerId': ACCOUNT, 'CidrBlock': INSIDE, 'Region': 'eu-west-1'}
    peer = {'VpcId': 'vpc-peer', 'OwnerId': OTHER_ACCOUNT, 'CidrBlock': '10.9.0.0/16', 'Region': 'eu-west-1'}
    route = {'DestinationCidrBlock': destination, 'VpcPeeringConnectionId': connection_id, 'State': 'active',
             'Origin': 'CreateRoute'}
    connection = {'VpcPeeringConnectionId': connection_id, 'Status': {'Code': 'active'}, 'Tags': [],
                  'RequesterVpcInfo': own, 'AccepterVpcInfo': peer}
    return (connection, {
        'RouteTableId': 'rtb-' + connection_id, 'VpcId': 'vpc-1', 'OwnerId': ACCOUNT, 'Associations': [],
        'Routes': [route]})


def in_vpc(member, items):
    """A listing that respects the filter for one VPC, as AWS does."""
    def listing(request):
        wanted = next((rule['Values'] for rule in request.get('Filters', []) if rule['Name'] == 'vpc-id'), None)
        return {member: [item for item in items if wanted is None or item['VpcId'] in wanted]}

    return listing


def user_data(texts):
    """DescribeInstanceAttribute: the start script of an instance, which AWS returns in Base64."""
    def answer(request):
        text = texts.get(request['InstanceId'])
        value = {'Value': base64.b64encode(text.encode()).decode()} if text else {}
        return {'InstanceId': request['InstanceId'], 'UserData': value}

    return answer


def sharing(public_snapshots):
    """DescribeSnapshotAttribute: "all" may create volumes from a public snapshot."""
    return lambda request: {'SnapshotId': request['SnapshotId'], 'CreateVolumePermissions': (
        [{'Group': 'all'}] if request['SnapshotId'] in public_snapshots else [])}
