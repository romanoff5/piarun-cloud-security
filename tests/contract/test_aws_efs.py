"""EFS file systems as their collector delivers them, from answers that a test describes by hand."""
import pytest

from tests.contract.aws_account import ACCOUNT, NOW, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged


def system(name, **change):
    return {'FileSystemId': name, 'OwnerId': ACCOUNT, 'CreationToken': 't', 'CreationTime': NOW, 'LifeCycleState': 'available',
            'NumberOfMountTargets': 1, 'SizeInBytes': {'Value': 1}, 'PerformanceMode': 'generalPurpose', 'Tags': [], **change}


def target(name, **change):
    return {'MountTargetId': name, 'FileSystemId': 'fs-1', 'SubnetId': 'subnet-00000001', 'LifeCycleState': 'available', **change}


TAGS = [{'Key': 'team', 'Value': 'data'}]


def collect_systems(*systems, **answers):
    """(file systems, gaps, account)"""
    every = {'DescribeFileSystems': {'FileSystems': list(systems)}, 'ListTagsForResource': {'Tags': TAGS},
             'DescribeMountTargets': {'MountTargets': [target('fsmt-00000001')]},
             'DescribeMountTargetSecurityGroups': {'SecurityGroups': ['sg-00000001']}, **answers}
    service, gaps, account = collect('efs', {'efs:' + name: answer for name, answer in every.items()})
    return service['regions'][REGION]['filesystems'], gaps, account


def test_a_file_system_with_its_mount_targets():
    found, gaps, account = collect_systems(system('fs-1', Name='files', Encrypted=False), system('fs-2'))
    assert gaps == [] and account.messages == 0
    expected = {name: value for name, value in system('fs-1', Encrypted=False).items() if name not in ('FileSystemId', 'Tags')}
    assert found['fs-1'] == {
        **expected, 'name': 'files', 'tags': TAGS, 'arn': f'arn:aws:elasticfilesystem:{REGION}:{ACCOUNT}:file-system/fs-1',
        'MountTargets': {'fsmt-00000001': target('fsmt-00000001', SecurityGroups=['sg-00000001'])}}
    assert found['fs-2']['name'] is None


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('FileSystems', ('Marker', 'NextMarker'), [system('fs-1')], [system('fs-2')])
    found, gaps, _ = collect_systems(DescribeFileSystems=pages)
    assert gaps == [] and list(found) == ['fs-1', 'fs-2']
    for problem, gap in ((denied(), ('denied', 'efs', 'AccessDenied', REGION)),
                         (error('Throttling'), ('failed', 'efs', 'DescribeFileSystemsThrottling', REGION))):
        found, gaps, _ = collect_systems(DescribeFileSystems=broken_later(pages, 'Marker', problem))
        assert list(found) == ['fs-1'] and found['fs-1']['tags'] == TAGS and gaps == [gap]


@pytest.mark.parametrize('operation, gap', [
    ('ListTagsForResource', ('denied', 'efs', 'AccessDenied', None)),
    ('DescribeMountTargets', ('denied', 'efs', 'AccessDenied', REGION)), ('DescribeMountTargetSecurityGroups', None)])
def test_one_refused_detail_keeps_the_file_system(operation, gap):
    found, gaps, account = collect_systems(system('fs-1'), **{operation: denied()})
    assert gaps == ([gap] if gap else []) and account.messages == 1
    assert found['fs-1']['tags'] == ([] if operation == 'ListTagsForResource' else TAGS)
    assert found['fs-1']['MountTargets'] == {
        'DescribeMountTargets': {}, 'DescribeMountTargetSecurityGroups': {'fsmt-00000001': target('fsmt-00000001')}}.get(
            operation, {'fsmt-00000001': target('fsmt-00000001', SecurityGroups=['sg-00000001'])})


def test_a_failure_of_the_first_page_is_a_gap():
    found, gaps, account = collect_systems(DescribeFileSystems=error('InternalServerError'))
    assert found == {} and gaps == [('failed', 'efs', 'DescribeFileSystemsInternalServerError', REGION)] and account.messages == 1
