"""Fakes that break one rule of their contract each. The suites have to notice every one of them."""
import asyncio
import itertools

from piarun.model import CheckedItem, Evidence, Finding, Outcome
from tests.contract.fakes import FakeEngine, FakeProvider, FakeReport, VersioningRule
from tests.contract.model_samples import ref


class SwallowsRefusal(FakeProvider):
    async def read(self, service, region, limit):
        return [part for part in await super().read(service, region, limit) if hasattr(part, 'ref')]


class EndsWithError(FakeProvider):
    def gap(self, service, region, error):
        raise error


class IgnoresCancellation(FakeProvider):
    async def collect(self, selection, parallel):
        try:
            async for part in super().collect(selection, parallel):
                yield part
        except asyncio.CancelledError:
            pass


class LeavesRequests(FakeProvider):
    async def stop(self, tasks):
        pass


class WithoutLimit(FakeProvider):
    def collect(self, selection, parallel):
        return super().collect(selection, 100)


class ReadsEverything(FakeProvider):
    async def collect(self, selection, parallel):
        for where in self.cloud.content:
            await self.cloud.names(*where)
        async for part in super().collect(selection, parallel):
            yield part


class RandomOrder(FakeEngine):
    """Changes the order every time, so that the test does not depend on luck."""

    def __init__(self):
        self.calls = itertools.count()

    def evaluate(self, account, inventory, rules):
        findings = super().evaluate(account, inventory, rules)
        first = next(self.calls) % len(findings)
        return findings[first:] + findings[:first]


class StopsAtError(FakeEngine):
    def decided(self, rule, subject, inventory):
        return list(rule.decide(subject, inventory))


class DropsErrors(FakeEngine):
    def decided(self, rule, subject, inventory):
        decided = super().decided(rule, subject, inventory)
        return [item for item in decided if getattr(item, 'outcome', '') is not Outcome.UNKNOWN]


class QuotesErrors(FakeEngine):
    def decided(self, rule, subject, inventory):
        try:
            return list(rule.decide(subject, inventory))
        except Exception as error:
            return [CheckedItem(subject.ref, Outcome.UNKNOWN, Evidence({'error': str(error)}, rule.id))]


class HidesGaps(FakeEngine):
    def finding(self, account, inventory, rule):
        found = super().finding(account, inventory, rule)
        return Finding(found.service, found.rule_id, found.level, found.text, found.items)


class ForgetsService(FakeEngine):
    def finding(self, account, inventory, rule):
        kinds = tuple(kind for kind in rule.kinds if kind)
        return super().finding(account, inventory, Without(rule, kinds) if kinds else rule)


class Without:
    """A rule that names fewer kinds."""

    def __init__(self, rule, kinds):
        self.id, self.service, self.level, self.text, self.kinds = rule.id, rule.service, rule.level, rule.text, kinds
        self.decide = rule.decide


class ForgetsGapsOfRules(FakeEngine):
    def decided(self, rule, subject, inventory):
        return [part for part in super().decided(rule, subject, inventory) if isinstance(part, CheckedItem)]


class MissingIsSecure(VersioningRule):
    def decide(self, subject, inventory):
        value = subject.properties.get('versioning', True)
        yield CheckedItem(subject.ref, Outcome.SECURE if value else Outcome.INSECURE, Evidence({'versioning': value}, 'x'))


class WithoutEvidence(VersioningRule):
    def decide(self, subject, inventory):
        yield CheckedItem(subject.ref, Outcome.UNKNOWN)


class AboutOthers(VersioningRule):
    def decide(self, subject, inventory):
        yield CheckedItem(ref('other'), Outcome.UNKNOWN, Evidence({}, 'x'))


class HidesUnknown(FakeReport):
    def lines(self, results):
        return (line for line in super().lines(results) if line[0] != 'unknown')


class WritesMore(FakeReport):
    def write(self, results, folder):
        paths = super().write(results, folder)
        (folder / 'debug.txt').write_text('synthetic', encoding='utf-8')
        return paths


class HidesFailure(FakeReport):
    def write(self, results, folder):
        try:
            return super().write(results, folder)
        except OSError:
            return ()
