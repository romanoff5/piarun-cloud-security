"""AWS Config as its collector delivers it, from answers that a test describes by hand."""
from piarun.providers.aws import get_non_provider_id
from tests.contract.aws_account import ACCOUNT, NOW, REGION
from tests.contract.aws_errors import denied, error
from tests.contract.network_collection import broken_later, collect, paged

RECORDER = f'arn:aws:config:{REGION}:{ACCOUNT}:configuration-recorder/default/1'
SOURCE = {'Owner': 'AWS', 'SourceIdentifier': 'S3_BUCKET_VERSIONING_ENABLED'}


def rule(name, **change):
    return {'ConfigRuleName': name, 'Source': SOURCE, **change}


def collect_config(*rules, **answers):
    """(Region, gaps, account)"""
    every = {'DescribeConfigRules': {'ConfigRules': list(rules)}, **answers}
    service, gaps, account = collect('config', {'config:' + name: answer for name, answer in every.items()}, finalize=True)
    assert service['rules_count'] == len(service['regions'][REGION]['rules'])
    return service['regions'][REGION], gaps, account


def names(found):
    assert all(key == get_non_provider_id(item['name']) for key, item in found.items())
    return [item['name'] for item in found.values()]


def test_a_rule_with_everything_and_one_with_little():
    whole = rule('versioning', ConfigRuleArn='arn:rule', ConfigRuleId='config-rule-1', Description='d', InputParameters='{}',
                 Scope={'ComplianceResourceTypes': ['AWS::S3::Bucket']}, MaximumExecutionFrequency='One_Hour', ConfigRuleState='ACTIVE',
                 CreatedBy='nobody reads this')
    found, gaps, account = collect_config(whole, rule('plain'))
    assert gaps == [] and account.messages == 0 and names(found['rules']) == ['versioning', 'plain']
    assert found['rules'][get_non_provider_id('versioning')] == {
        'id': 'config-rule-1', 'arn': 'arn:rule', 'name': 'versioning', 'description': 'd', 'source': SOURCE, 'input_parameters': '{}',
        'scope': {'ComplianceResourceTypes': ['AWS::S3::Bucket']}, 'maximum_execution_frequency': 'One_Hour', 'state': 'ACTIVE'}
    assert found['rules'][get_non_provider_id('plain')] == {
        **dict.fromkeys(('id', 'arn', 'description', 'scope', 'input_parameters', 'maximum_execution_frequency', 'state')),
        'name': 'plain', 'source': SOURCE}


def test_every_page_of_rules_is_read_and_a_failed_one_keeps_those_before():
    pages = paged('ConfigRules', ('NextToken', 'NextToken'), [rule('one')], [rule('two')])
    found, gaps, _ = collect_config(DescribeConfigRules=pages)
    assert gaps == [] and names(found['rules']) == ['one', 'two']
    for problem, gap in ((denied(), ('denied', 'config', 'AccessDenied', REGION)),
                         (error('Throttling'), ('failed', 'config', 'DescribeConfigRulesThrottling', REGION))):
        found, gaps, _ = collect_config(DescribeConfigRules=broken_later(pages, 'NextToken', problem))
        assert names(found['rules']) == ['one'] and gaps == [gap]


def test_a_failure_of_the_first_page_of_rules_is_a_gap():
    found, gaps, account = collect_config(DescribeConfigRules=error('InternalFailure'))
    assert found['rules'] == {} and gaps == [('partial', 'config', 'ConfigRules', None)] and account.messages == 1


def recorder_answers(**change):
    group = {'allSupported': True, 'recordingStrategy': {'useOnly': 'ALL_SUPPORTED_RESOURCE_TYPES'}}
    return {'ListConfigurationRecorders': {'ConfigurationRecorderSummaries': [
                {'arn': RECORDER, 'name': 'default', 'recordingScope': 'PAID'}]},
            'DescribeConfigurationRecorders': {'ConfigurationRecorders': [
                {'arn': RECORDER, 'name': 'default', 'roleARN': 'arn:role', 'recordingGroup': group, 'recordingScope': 'PAID'}]},
            'DescribeConfigurationRecorderStatus': {'ConfigurationRecordersStatus': [
                {'arn': RECORDER, 'name': 'default', 'recording': True, 'lastStatus': 'SUCCESS', 'lastStartTime': NOW}]}, **change}


def test_a_recorder_with_its_status():
    found, gaps, _ = collect_config(**recorder_answers())
    assert gaps == [] and found['recorders_inventory_status'] == 'complete' and names(found['recorders']) == ['default']
    item, = found['recorders'].values()
    assert item['region'] == REGION and item['arn'] == RECORDER and item['role_ARN'] == 'arn:role' and item['service_principal'] is None
    assert item['enabled'] is item['status_complete'] is True and item['last_status'] == 'SUCCESS' and item['last_start_time'] == NOW
    assert item['recording_strategy'] == {'useOnly': 'ALL_SUPPORTED_RESOURCE_TYPES'} == item['recording_group']['recordingStrategy']


def test_a_refused_status_or_list_does_not_look_like_no_recorder():
    found, gaps, _ = collect_config(**recorder_answers(DescribeConfigurationRecorderStatus=denied()))
    item, = found['recorders'].values()
    assert item['enabled'] is None and item['status_complete'] is False
    assert gaps == [('partial', 'config', 'RecorderStatusUnavailable', None)]
    found, gaps, _ = collect_config(**recorder_answers(DescribeConfigurationRecorders=denied()))
    assert found['recorders'] == {} and found['recorders_inventory_status'] == 'failed' and gaps
