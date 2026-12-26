"""Reusable checks of piarun.engine.Engine, with rules of their own."""
from piarun.model import CheckedItem, Evidence, FindingStatus, Inventory, Level, Outcome, Results, RuleText, Run, Unlisted
from piarun.rules import SERVICE
from tests.contract.model_samples import ACCOUNT, SOURCE, bucket, gap, place
from tests.contract.suite import problems_of


SENSITIVE = 'synthetic-sensitive-message'
BUCKETS = Inventory((bucket('bad', versioning=False), bucket('good', versioning=True), bucket('strange', versioning='?')))


class SampleRule:
    """Decides by one property, and fails for a value that it does not expect."""

    kinds, text = ('buckets',), RuleText('Sample')

    def __init__(self, rule_id='sample', service='s3', level=Level.DANGER):
        self.id, self.service, self.level = rule_id, service, level

    def decide(self, subject, inventory):
        value = subject.properties['versioning']
        if not isinstance(value, bool):
            raise RuntimeError(SENSITIVE)
        yield CheckedItem(subject.ref, Outcome.SECURE if value else Outcome.INSECURE, Evidence({'versioning': value}, SOURCE))


class AccountRule(SampleRule):
    kinds = ()

    def decide(self, subject, inventory):
        yield CheckedItem(subject, Outcome.INSECURE, Evidence({'buckets': len(inventory.resources)}, SOURCE))


class EverywhereRule(SampleRule):
    """Asks about buckets and about the service beside them, and says that something in the service was not collected."""

    kinds = ('buckets', SERVICE)

    def decide(self, subject, inventory):
        if subject == place():
            yield gap(reason='NotCollected')
        yield CheckedItem(getattr(subject, 'ref', subject), Outcome.SECURE, Evidence({'seen': True}, SOURCE))


RULES = (SampleRule('b'), SampleRule('a', level=Level.REVIEW), SampleRule('c', 'ec2'), AccountRule('d'))


class EngineChecks:
    def __init__(self, engine):
        self.engine = engine

    def findings(self, inventory=BUCKETS, rules=RULES):
        return self.engine.evaluate(ACCOUNT, inventory, rules)

    def one_for_each_rule(self):
        described = [(found.service, found.rule_id, found.level, found.text) for found in self.findings()]
        return described == sorted(((rule.service, rule.id, rule.level, rule.text) for rule in RULES), key=lambda row: row[:2])

    def repeatable(self):
        reordered = Inventory(BUCKETS.resources[::-1])
        first = self.findings()
        return isinstance(first, tuple) and all(
            self.findings(*again) == first for again in ((), (), (reordered,), (BUCKETS, RULES[::-1])))

    def outcomes(self):
        found = next(found for found in self.findings() if found.rule_id == 'b')
        return {item.resource.id: item.outcome.value for item in found.items} == {
            'bad': 'insecure', 'good': 'secure', 'strange': 'unknown'}

    def about_the_account(self):
        found = next(found for found in self.findings() if found.rule_id == 'd')
        return [(item.resource.service, item.evidence.values['buckets']) for item in found.items] == [('s3', 3)]

    def names_gaps(self):
        inventory = Inventory(BUCKETS.resources, (gap('s3', 'eu-west-1'),))
        findings = self.findings(inventory)
        Results(ACCOUNT, Run('', '', ''), ('s3', 'ec2'), inventory, findings)  # Refuses a finding that claims too much.
        return all(found.gaps == inventory.gaps_of(found.service) for found in findings)

    def service_beside_resources(self):
        found, = self.findings(rules=(EverywhereRule('e'),))
        return found.numbers.secure == 4 and [item.resource for item in found.items].count(place()) == 1

    def gaps_of_a_rule(self):
        found, = self.findings(rules=(EverywhereRule('e'),))
        return found.gaps == (gap(reason='NotCollected'),) and found.status is FindingStatus.INCOMPLETE

    def silent_about_messages(self):
        return SENSITIVE not in repr(self.findings())

    def lists_everything(self):
        return all(found.unlisted == Unlisted() and all(item.evidence for item in found.items) for found in self.findings())


def engine_problems(engine):
    checks = EngineChecks(engine)
    return problems_of({
        'one finding for each rule, in order': checks.one_for_each_rule,
        'the same input gives the same output': checks.repeatable,
        'an error in a rule is an unknown item, and the others stay': checks.outcomes,
        'a rule without kinds decides once about the account': checks.about_the_account,
        'a rule can ask about the service beside its resources': checks.service_beside_resources,
        'a gap that a rule names makes its finding incomplete': checks.gaps_of_a_rule,
        'findings name the gaps of their service': checks.names_gaps,
        'no message of an error in the evidence': checks.silent_about_messages,
        'every item is listed and has evidence': checks.lists_everything,
    })
