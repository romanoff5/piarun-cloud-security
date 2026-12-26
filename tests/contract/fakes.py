"""The smallest provider, rules, engine and report that keep their contracts. They know neither a cloud nor the scanner."""
import asyncio
import json

from piarun.model import (
    GLOBAL, CheckedItem, Evidence, Finding, Gap, GapStatus, Level, Marker, Outcome, Place, Resource, ResourceRef, RuleText)
from piarun.rules import SERVICE
from tests.contract.model_samples import place


class FakeCloud:
    """An API with two services. A test decides what it refuses, and sees what was asked."""

    content = {('s3', GLOBAL): ('plain', 'kept'), ('ec2', 'eu-west-1'): ('one', 'two'), ('ec2', 'us-east-1'): ('three',)}

    def __init__(self):
        self.refused, self.broken, self.asked = set(), set(), []
        self.held, self.active, self.peak = False, 0, 0

    async def names(self, service, region):
        self.asked.append((service, region))
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            await (asyncio.Event().wait() if self.held else asyncio.sleep(0))
            if service in self.refused:
                raise PermissionError('synthetic')
            if service in self.broken:
                raise RuntimeError('synthetic')
            return self.content[service, region]
        finally:
            self.active -= 1


class FakeProvider:
    permissions = {'s3': frozenset({'s3:ListAllMyBuckets'}), 'ec2': frozenset({'ec2:DescribeInstances'})}

    def __init__(self, cloud):
        self.cloud = cloud

    async def read(self, service, region, limit):
        try:
            async with limit:
                names = await self.cloud.names(service, region)
        except Exception as error:
            return [self.gap(service, region, error)]
        return [Resource(ResourceRef(place(service, region), 'things', name), name, properties={'versioning': name == 'kept'})
                for name in names]

    def gap(self, service, region, error):
        refused = isinstance(error, PermissionError)
        return Gap(place(service, region), GapStatus.DENIED if refused else GapStatus.FAILED, type(error).__name__)

    async def collect(self, selection, parallel):
        limit = asyncio.Semaphore(parallel)
        tasks = [asyncio.create_task(self.read(service, region, limit)) for service, region in self.cloud.content
                 if service in selection.services and selection.includes(region)]
        try:
            for service in sorted(selection.services - set(self.permissions)):
                yield Gap(place(service, None), GapStatus.UNSUPPORTED, 'UnknownService')
            for finished in asyncio.as_completed(tasks):
                for part in await finished:
                    yield part
        finally:
            await self.stop(tasks)

    async def stop(self, tasks):
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


class VersioningRule:
    id, service, level, kinds = 's3-bucket-no-versioning', 's3', Level.WARNING, ('things',)
    text = RuleText('Bucket without versioning', references=('https://docs.aws.amazon.com/',))

    def decide(self, subject, inventory):
        value = subject.properties.get('versioning', Marker.ABSENT)
        outcome = {True: Outcome.SECURE, False: Outcome.INSECURE}[value] if isinstance(value, bool) else Outcome.UNKNOWN
        yield CheckedItem(subject.ref, outcome, Evidence({'versioning': value}, 's3:GetBucketVersioning'), 'versioning')


class AnyInstanceRule:
    """A rule about the service in the account: is there at least one instance?"""

    id, service, level, kinds = 'ec2-no-instance', 'ec2', Level.REVIEW, ()
    text = RuleText('No instance')

    def decide(self, subject, inventory):
        found = len(inventory.of_kind('ec2', ['things']))
        missing = Outcome.UNKNOWN if inventory.gaps_of('ec2') else Outcome.INSECURE
        evidence = Evidence({'instances': found}, 'ec2:DescribeInstances')
        yield CheckedItem(subject, Outcome.SECURE if found else missing, evidence)


class FakeEngine:
    def evaluate(self, account, inventory, rules):
        ordered = sorted(rules, key=lambda rule: (rule.service, rule.id))
        return tuple(self.finding(account, inventory, rule) for rule in ordered)

    def finding(self, account, inventory, rule):
        whole = Place(account.provider, account.account, rule.service, GLOBAL, account.partition)
        subjects = (whole,) if not rule.kinds or SERVICE in rule.kinds else ()
        subjects += inventory.of_kind(rule.service, rule.kinds)
        parts = [part for subject in subjects for part in self.decided(rule, subject, inventory)]
        items = tuple(part for part in parts if isinstance(part, CheckedItem))
        gaps = {*inventory.gaps_of(rule.service), *(part for part in parts if isinstance(part, Gap))}
        return Finding(rule.service, rule.id, rule.level, rule.text, items, gaps=tuple(gaps))

    def decided(self, rule, subject, inventory):
        try:
            return list(rule.decide(subject, inventory))
        except Exception as error:
            evidence = Evidence({'error': type(error).__name__}, rule.id)
            return [CheckedItem(getattr(subject, 'ref', subject), Outcome.UNKNOWN, evidence)]


class FakeReport:
    def lines(self, results):
        for finding in results.findings:
            yield finding.service, finding.rule_id, finding.status.value, *finding.numbers
            for item in finding.flagged + finding.with_outcome(Outcome.UNKNOWN):
                yield item.outcome.value, getattr(item.resource, 'id', results.account.account), item.setting
        for gap in results.inventory.gaps:
            yield gap.place.service, gap.place.region, gap.status.value, gap.reason

    def write(self, results, folder):
        path = folder / 'report.jsonl'
        path.write_text(''.join(json.dumps(line) + '\n' for line in self.lines(results)), encoding='utf-8')
        return (path,)
