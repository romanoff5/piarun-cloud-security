"""Historical paths of Azure findings, for rules whose equivalence was shown on both routes.

An alias connects a finding with one path of an earlier report. It moves no exception and changes no report.
tests/test_pci09a_azure_bridge_parity.py runs both routes; a rule comes into the table only with such a test.
"""
import dataclasses

from piarun.engine import path_of
from piarun.model import CheckedItem, Outcome, ResourceRef, Results
from ScoutSuite.providers import utils


@dataclasses.dataclass(frozen=True)
class EquivalentRule:
    """collection, setting: names in the path of the earlier report."""

    rule_id: str
    legacy_rule_id: str
    collection: str
    setting: str


EQUIVALENT_RULES = (
    EquivalentRule('azure.storage.non-https-transfer-allowed', 'storageaccount-account-allowing-clear-text',
                   'storage_accounts', 'https_traffic_enabled'),
)


def legacy_item_path(rule: EquivalentRule, item: CheckedItem) -> str:
    """The earlier collector hashed the lower-case ARM identifier of a storage account."""
    ref = item.resource
    if not isinstance(ref, ResourceRef):
        raise ValueError(f'{rule.rule_id}: an item of the service itself has no earlier path')
    place = ref.place
    return '.'.join((place.service, 'subscriptions', place.account, rule.collection,
                     utils.get_non_provider_id(ref.id.lower()), rule.setting))


class LegacyAliases:
    """Earlier paths of the insecure items of one subscription. A path that fits several items fits none."""

    def __init__(self, results: Results):
        findings = {finding.rule_id: finding for finding in results.findings}
        self._items, self.ambiguous = {}, set()
        for rule in EQUIVALENT_RULES:
            for item in findings[rule.rule_id].with_outcome(Outcome.INSECURE) if rule.rule_id in findings else ():
                self._add((rule.legacy_rule_id, legacy_item_path(rule, item)), item)

    def _add(self, name, item):
        if name in self._items or name in self.ambiguous:
            self._items.pop(name, None)
            self.ambiguous.add(name)
        else:
            self._items[name] = item

    def paths(self, legacy_rule_id):
        return sorted(path for rule, path in self._items if rule == legacy_rule_id)

    def find(self, legacy_rule_id, path):
        """The item, or None if the rule has no shown equivalent, nothing fits, or more than one item does."""
        return self._items.get((legacy_rule_id, path))


def legacy_alias(scopes, view):
    """Lookup for exceptions of the earlier route: (service, rule, entry) to (rule, path in a tenant view), or None."""
    known = [LegacyAliases(results) for results in scopes]
    rules = {rule.legacy_rule_id: rule.rule_id for rule in EQUIVALENT_RULES}

    def find(service, legacy_rule_id, entry):
        items = [item for aliases in known if (item := aliases.find(legacy_rule_id, entry))]
        if legacy_rule_id not in rules or len(items) > 1:
            return None
        path = path_of(view.item(items[0], {})) if items else entry
        return rules[legacy_rule_id], path

    return find
