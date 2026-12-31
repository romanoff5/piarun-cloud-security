"""Synthetic Azure discovery records and assertions shared by the rule contract tests."""

from dataclasses import replace

from piarun.engine import AssessmentEngine
from piarun.model import GLOBAL, Finding, Gap, GapStatus, Inventory, Outcome, Place, Resource, ResourceRef
from piarun.rules import Rule


SUB = '11111111-2222-4333-8444-555555555555'
TENANT = 'aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee'
SUB_ID = f'/subscriptions/{SUB}'
ROOT = f'{SUB_ID}/resourceGroups/rg-synthetic/providers'
ACCOUNT = Place('azure', SUB, partition='public')


def graph(kind: str, identity: str, values: dict) -> Resource:
    place = Place('azure', TENANT, 'aad', GLOBAL, 'public')
    return Resource(ResourceRef(place, kind, identity), properties={'id': identity, **values})


def arm(label: str, kind: str, identity: str, values: dict, parent: Resource | None = None) -> Resource:
    place = Place('azure', SUB, label, 'eastus', 'public')
    within = (*parent.ref.within, parent.ref.kind, parent.ref.id) if parent else ()
    payload = {'id': identity, 'location': 'eastus', 'properties': values}
    return Resource(ResourceRef(place, kind, identity, within), properties=payload)


def missing(resource: Resource, operation: str) -> Gap:
    return Gap(resource.ref.place, GapStatus.DENIED, 'synthetic_denial', operation)


def finding(rule: Rule, *parts: Resource | Gap) -> Finding:
    return AssessmentEngine().evaluate(ACCOUNT, Inventory.of(parts), (rule,))[0]


def denied(resource: Resource) -> Resource:
    return replace(resource, properties={'id': resource.ref.id})


class RuleAssertions:
    def four_outcomes(self, rule: Rule, flagged: tuple, secure: tuple, failure: tuple, expected: tuple) -> None:
        adverse, good, unread, level = expected
        for parts, outcome, required in ((flagged, Outcome.INSECURE, adverse),
                                         (secure, Outcome.SECURE, good),
                                         (failure, Outcome.UNKNOWN, unread)):
            with self.subTest(rule=rule.id, outcome=outcome):
                result = finding(rule, *parts)
                self.assertEqual((result.rule_id, result.level), (rule.id, level))
                items = result.with_outcome(outcome)
                self.assertEqual(len(items), 1)
                self.assertEqual(items[0].resource, parts[0].ref)
                self.assertEqual(result.numbers.flagged, int(outcome is Outcome.INSECURE))
                self.assertEqual(items[0].evidence.values.get(required[0]), required[1])
                if outcome is Outcome.UNKNOWN:
                    self.assertTrue(result.lacks_data)
        empty = finding(rule)
        self.assertEqual(empty.numbers.checked, 0)
        self.assertFalse(empty.lacks_data)
