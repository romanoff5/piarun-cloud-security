"""Export and comparison of saved reports, which the scanner has, over the files of the independent Azure route."""
import pytest

from piarun.contracts.azure import write_tenant_report
from ScoutSuite.core.findings_report import FORMATS, compare_results, finding_rows, load_results
from tests.contract.azure_bridge_harness import FIRST, SECOND, TENANT
from tests.contract.azure_report_cases import BROAD, HTTPS, SECRET, assessed, report_of, tenant_cloud


def written(folder, report, suffix):
    path = folder / f'results{suffix}'
    write_tenant_report(path, report)
    return path


@pytest.mark.parametrize('suffix', ['.js', '.db'])
def test_the_shared_tools_read_the_file(tmp_path, suffix):
    results = load_results(written(tmp_path, report_of(assessed()), suffix))
    rows = finding_rows(results)
    flagged = [row for row in rows if row['rule_id'] == HTTPS and row['status'] == 'flagged']
    assert {(row['account_id'], row['region'], row['resource_name']) for row in flagged} == {(TENANT, 'westeurope', 'one.two')}
    assert {row['resource_id'].split('/')[2] for row in flagged} == {FIRST, SECOND}
    assert all(SECRET not in write(rows, results) for write in FORMATS.values())


def test_another_open_rule_in_the_same_group_is_no_unchanged_finding(tmp_path):
    def saved(names, suffix):
        report = report_of(assessed(tenant_cloud(names), {'network'}, (FIRST, SECOND)))
        return load_results(written(tmp_path, report, suffix))
    before, after = saved(('a', 'b'), '.js'), saved(('a', 'c'), '.db')
    changes = {row['resource_path'][-1]: (row['change'], row['reason']) for row in compare_results(before, after)['items']
               if row['rule_id'] == BROAD and row['resource_path'].endswith(('securityRules/b', 'securityRules/c'))}
    assert changes == {'b': ('resolved', 'resource_or_setting_removed'), 'c': ('new', '')}
