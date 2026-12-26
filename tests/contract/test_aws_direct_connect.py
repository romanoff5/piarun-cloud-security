"""Direct Connect as its collector delivers it, from answers that a test describes by hand."""
import pytest

from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import collect

PROBLEMS = [  # Status and code of the gap.
    (denied(), 'denied', 'AccessDenied'), (error('ThrottlingException'), 'failed', 'ThrottlingException')]


def connection(name, **change):
    return {'connectionId': name, 'connectionName': 'line ' + name, 'ownerAccount': ACCOUNT, 'connectionState': 'available',
            'region': REGION, 'bandwidth': '1Gbps', 'encryptionMode': 'no_encrypt',
            'tags': [{'key': 'a', 'value': 'b'}], **change}


def test_a_direct_connect_connection_keeps_everything_that_aws_says():
    service, gaps, account = collect('directconnect', {
        'directconnect:DescribeConnections': {'connections': [connection('dxcon-1'), connection('dxcon-2')]}})
    found = service['regions'][REGION]
    assert gaps == [] and list(found['connections']) == ['dxcon-1', 'dxcon-2']
    assert (found['connections_count'], service['connections_count'], account.requests.total()) == (2, 2, 1)
    expected = connection('dxcon-1')
    del expected['connectionId'], expected['connectionName']
    assert found['connections']['dxcon-1'] == {
        **expected, 'id': 'dxcon-1', 'name': 'line dxcon-1',
        'arn': f'arn:aws:directconnect:{REGION}:{ACCOUNT}:connection/dxcon-1'}


@pytest.mark.parametrize('problem, status, code', PROBLEMS)
def test_refused_direct_connect_connections_are_a_gap(problem, status, code):
    service, gaps, account = collect('directconnect', {'directconnect:DescribeConnections': problem})
    assert service['regions'][REGION]['connections'] == {} and account.messages == 1
    assert gaps == [(status, 'directconnect', 'DescribeConnections' + code, None)]
