"""Which kinds of collection gaps the findings of today's scanner know about. Ticket 94 of PCI-04 describes the kinds."""
import pytest

from tests.gap_samples import CONTROLS, SAMPLES


def lacking(results, service, rule=''):
    """For each finding without a flagged item: whether it says that data is missing."""
    findings = results['services'][service]['findings']
    return {name: finding.get('assessment_status') == 'incomplete' for name, finding in findings.items()
            if not finding['flagged_items'] and rule in ('', name)}


def recorded(results):
    return {(issue['status'], issue['scope'], issue['reason_code']) for issue in results['collection_status']['issues']}


@pytest.mark.parametrize('service', CONTROLS)
def test_without_a_fault_nothing_is_missing(tmp_path, service):
    results = CONTROLS[service](tmp_path).results()
    assert recorded(results) == set() and set(lacking(results, service).values()) == {False}


@pytest.mark.parametrize('name', [name for name, sample in SAMPLES.items() if sample.arrives])
def test_a_gap_arrives_in_the_finding(tmp_path, name):
    sample = SAMPLES[name]
    results = sample.scan(tmp_path).results()
    assert sample.gap in recorded(results) if sample.gap else recorded(results) == set()
    assert set(lacking(results, sample.service, sample.rule).values()) == {True}


@pytest.mark.parametrize('name', [name for name, sample in SAMPLES.items() if not sample.arrives])
def test_known_gaps_that_do_not_arrive_today(tmp_path, name):
    """False clean findings, X-30, X-33 and X-34 in docs/pci/PCI-02/DISAGREEMENTS.md. The bridge has to do better."""
    sample = SAMPLES[name]
    results = sample.scan(tmp_path).results()
    assert recorded(results) == ({sample.gap} if sample.gap else set())
    assert results['collection_status']['complete'] is (sample.gap is None)
    assert set(lacking(results, sample.service).values()) == {False}
