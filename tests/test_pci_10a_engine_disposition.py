"""Verify the approved historical disposition against its independent handoff and modern IDs."""

from collections import Counter
from pathlib import Path
import re

from tests.test_pci_10a_engine_integration import RULES


_DOCS = Path(__file__).resolve().parents[1] / '.scratch' / 'pci-10a'


def _records(name, heading):
    """Read the identity rows under one heading of the approved Markdown documents."""
    document = (_DOCS / name).read_text(encoding='utf-8')
    prefix, found, section = document.partition(f'\n## {heading}\n')
    assert prefix and found
    table = section.split('\n##', 1)[0]
    return [tuple(cell.strip().strip('`') for cell in row.strip('|').split('|'))
            for row in table.splitlines() if row.startswith('| `')]


def test_disposition_has_one_record_for_every_independently_reviewed_historical_identity():
    inventory = _records('historical-compatibility-inventory.md', 'Rule inventory')
    disposition = _records('historical-disposition-v1.md', 'Complete record matrix')
    assert len(inventory) == len(disposition) == 181
    reviewed = {(service, rule) for rule, service, *_ in inventory}
    assigned = {(service, rule) for service, rule, *_ in disposition}
    assert len(reviewed) == len(assigned) == 181 and assigned == reviewed
    assert Counter(row[2] for row in disposition) == {
        'Enabled': 162, 'Enabled variant': 7, 'Unlisted': 8, 'Disabled': 2, 'Family': 2,
    }
    assert Counter(row[3] for row in disposition) == {
        'Changed': 50, 'Replaced': 41, 'Unsupported': 76, 'Retired': 10, 'Obsolete': 4,
    }
    assert all(row[5] and row[6] for row in disposition)


def test_related_controls_are_modern_rules_with_no_reused_historical_ids():
    document = (_DOCS / 'coverage-v1.md').read_text(encoding='utf-8')
    approved = [match[1] for match in re.finditer(r'^\| `(KSPM-[A-Z]+-[0-9]{2})` \|', document, re.M)]
    modern = {rule.id for rule in RULES}
    assert len(RULES) == len(approved) == len(modern) == 47 and modern == set(approved)
    disposition = _records('historical-disposition-v1.md', 'Complete record matrix')
    assert not modern.intersection(row[1] for row in disposition)
    for _, _, _, decision, related, *_ in disposition:
        candidates = set() if related == '—' else {value.strip().strip('`') for value in related.split(',')}
        assert candidates <= modern
        if decision in ('Changed', 'Replaced'):
            assert candidates


def test_changed_granularity_and_non_emitting_family_have_explicit_dispositions():
    records = {(row[0], row[1]): row[2:] for row in _records('historical-disposition-v1.md', 'Complete record matrix')}
    for rule in ('pod-host-network-true', 'pod-host-pid-true'):
        assert records['pod', rule] == ('Enabled', 'Replaced', 'KSPM-WI-01', 'Host namespaces', 'Workload')
    assert records['rbac', 'rbac-dangerous-grants'][-1] == 'Aggregate, OD-R5'
    assert records['loggingmonitoring', 'logging-monitoring-log-alert-not-exist-nsg'][:3] == ('Family', 'Unsupported', '—')
    assert records['loggingmonitoring', 'create_delete_firewall_rule_exist'][:3] == ('Enabled variant', 'Unsupported', '—')
