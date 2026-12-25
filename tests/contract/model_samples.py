"""Small synthetic objects of piarun.model for the tests of the new implementation."""
import datetime

from piarun.model import (
    GLOBAL, CheckedItem, Evidence, Finding, Gap, GapStatus, Level, Outcome, Place, Resource, ResourceRef, RuleText)


ACCOUNT = Place('aws', '111111111111', partition='aws')
SOURCE = 's3:GetBucketVersioning'
NOW = datetime.datetime(2026, 12, 25, tzinfo=datetime.timezone.utc)


def place(service='s3', region=GLOBAL):
    return Place('aws', ACCOUNT.account, service, region, 'aws')


def ref(name='plain', service='s3', region=GLOBAL, kind='buckets', within=()):
    return ResourceRef(place(service, region), kind, name, within)


def bucket(name='plain', **properties):
    return Resource(ref(name), name, f'arn:aws:s3:::{name}', {}, properties)


def gap(service='s3', region=GLOBAL, status=GapStatus.DENIED, reason='AccessDenied'):
    return Gap(Place('aws', ACCOUNT.account, service, region, 'aws'), status, reason)


def item(outcome=Outcome.INSECURE, name='plain', setting='versioning', key='', service='s3'):
    return CheckedItem(ref(name, service), outcome, Evidence({'versioning': outcome is Outcome.SECURE}, SOURCE), setting, key)


def finding(*outcomes, level=Level.WARNING, service='s3', rule='s3-bucket-no-versioning', **more):
    """A finding with one item for each outcome."""
    items = tuple(item(outcome, f'bucket-{number}', service=service) for number, outcome in enumerate(outcomes))
    return Finding(service, rule, level, RuleText('Bucket without versioning'), items, **more)
