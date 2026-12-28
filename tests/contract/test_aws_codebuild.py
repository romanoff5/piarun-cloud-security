"""CodeBuild projects as their collector delivers them, from answers that a test describes by hand."""
import pytest

from tests.contract.aws_account import ACCOUNT, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged


def arn(name):
    return f'arn:aws:codebuild:{REGION}:{ACCOUNT}:project/{name}'


def details(request):
    """BatchGetProjects: projects with a VPC, and none that is named "gone"."""
    network = {'vpcId': 'vpc-1', 'subnets': ['subnet-1'], 'securityGroupIds': ['sg-1']}
    gone = [name for name in request['names'] if name == 'gone']
    return {'projects': [{'name': name, 'arn': arn(name), 'serviceRole': 'arn:role', 'vpcConfig': network}
                         for name in request['names'] if name not in gone], **({'projectsNotFound': gone} if gone else {})}


def collect_projects(*names, **answers):
    """(projects, gaps, account)"""
    every = {'ListProjects': {'projects': list(names)}, 'BatchGetProjects': details, **answers}
    service, gaps, account = collect('codebuild', {'codebuild:' + name: answer for name, answer in every.items()})
    return service['regions'][REGION]['build_projects'], gaps, account


def known(name):
    return {'id': arn(name), 'arn': arn(name), 'name': name}


def in_vpc(name):
    return {**known(name), 'vpc': 'vpc-1', 'subnets': ['subnet-1'], 'security_groups': ['sg-1']}


def test_projects_with_their_network():
    found, gaps, account = collect_projects('build', 'gone', 'deploy')
    assert found == {arn(name): in_vpc(name) for name in ('build', 'deploy')} and gaps == [] and account.messages == 0
    assert account.requests['codebuild:BatchGetProjects'] <= 3


def test_a_project_without_a_vpc_or_with_an_empty_one():
    for config, fields in (({}, {}), ({'vpcConfig': {}}, {'vpc': None, 'subnets': None, 'security_groups': None})):
        answer = {'projects': [{'name': 'build', 'arn': arn('build'), **config}]}
        found, gaps, _ = collect_projects('build', BatchGetProjects=answer)
        assert found == {arn('build'): {**known('build'), **fields}} and gaps == []


def test_every_page_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('projects', ('nextToken', 'nextToken'), ['one'], ['two'])
    found, gaps, _ = collect_projects(ListProjects=pages)
    assert gaps == [] and list(found) == [arn('one'), arn('two')]
    for problem, gap in ((denied(), ('denied', 'codebuild', 'AccessDenied', REGION)),
                         (error('Throttling'), ('failed', 'codebuild', 'ListProjectsThrottling', REGION))):
        found, gaps, _ = collect_projects(ListProjects=broken_later(pages, 'nextToken', problem))
        assert found == {arn('one'): in_vpc('one')} and gaps == [gap]


@pytest.mark.parametrize('problem, status, code', [(denied(), 'denied', 'AccessDenied'), (error('Throttling'), 'failed', 'Throttling')])
def test_a_refused_detail_costs_only_itself(problem, status, code):
    def answer(request):
        if request['names'] == ['two']:
            raise problem
        return details(request)
    found, gaps, account = collect_projects('one', 'two', 'three', BatchGetProjects=answer)
    assert found == {arn('one'): in_vpc('one'), arn('two'): {**known('two'), 'details_collection_status': 'failed'},
                     arn('three'): in_vpc('three')}
    assert gaps == [(status, 'codebuild', 'BatchGetProjects' + code, REGION)] and account.messages == 1


def test_a_failure_of_the_first_page_is_a_gap():
    found, gaps, account = collect_projects(ListProjects=error('InternalFailure'))
    assert found == {} and gaps == [('failed', 'codebuild', 'ListProjectsInternalFailure', REGION)] and account.messages == 1
