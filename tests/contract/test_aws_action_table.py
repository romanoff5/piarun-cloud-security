"""Ticket 109: the table of AWS actions is what AWS published on the day that it names."""
import datetime
import hashlib
import json

from tests.fixtures import ROOT


S3 = json.loads((ROOT / 'piarun/rules/data/aws-actions.json').read_text(encoding='utf-8'))['services']['s3']
# Calculated from the page of AWS itself, on the day in "read": docs/pci/PCI-06/ACTION-TABLE.md says how.
PUBLISHED = '656001d8030ca182b91b5d787a8af5d7df9bc9a92d5b8cab9e79f850d3465b6d'


def test_the_table_is_the_published_one():
    lines = sorted(f"{name}:{','.join(types)}" for name, types in S3['actions'].items())
    assert len(lines) == 183 and hashlib.sha256('\n'.join(lines).encode()).hexdigest() == PUBLISHED


def test_the_table_names_a_day_for_its_review_within_half_a_year():
    """It does not fail when that day has passed: the review is documented, and no build breaks because of the calendar."""
    read, review = (datetime.date.fromisoformat(S3[field]) for field in ('read', 'review_by'))
    assert datetime.timedelta(0) < review - read <= datetime.timedelta(days=183)
