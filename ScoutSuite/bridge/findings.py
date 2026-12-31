"""Findings of piarun in the results of the scanner, with the fields that only the scanner knows.

Classifiers, confidence and cards come from the scanner. A finding is incomplete if the engine or the evidence says so.
"""
import re
from types import SimpleNamespace

from piarun.contracts import to_schema_1
from piarun.engine import path_of
from piarun.model import GLOBAL, Level, Outcome, Place, Results
from piarun.rules import DeclaredRule
from ScoutSuite.bridge.collected import NO_RUN
from ScoutSuite.bridge.evidence import EvidenceReader
from ScoutSuite.bridge.rulesets import as_the_scanner_sees_it
from ScoutSuite.core import console
from ScoutSuite.core.finding_cards import build_resource_cards
from ScoutSuite.core.finding_confidence import build_finding_confidence
from ScoutSuite.core.policy_profiles import add_policy_fields


OF_THE_ENGINE = ('description', 'level', 'items', 'checked_items', 'flagged_items')
OF_THE_RULE = ('rationale', 'remediation', 'compliance', 'references')
IF_ANY = ('id_suffix', 'class_suffix', 'display_path')
REGION = re.compile(r'[A-Za-z0-9-]{1,64}')  # RunContext refuses other names. Then the gap concerns every Region.


def _rules_by_id(ruleset):
    """{(service, rule ID): rule as the scanner sees it}, without those that nobody can read."""
    return {(rule.service, rule.id): as_the_scanner_sees_it(rule) for rule in ruleset.rules if isinstance(rule, DeclaredRule)}


def _unread_rule(finding):
    """Stands for a rule that nobody could read. Nobody can check its evidence, so its finding is incomplete."""
    return SimpleNamespace(path=finding.service, service=finding.service, filename=finding.rule_id, evidence_policy='not read',
                           rationale=finding.text.rationale, remediation=finding.text.remediation,
                           references=list(finding.text.references))


class FindingWriter:
    """context: gets a gap for everything that the evaluation could not decide, so that the report is not called complete."""

    def __init__(self, provider, ruleset, inventory, context):
        self.services, self.ruleset, self.inventory, self.context = provider.services, ruleset, inventory, context
        self.rules, self.evidence = _rules_by_id(ruleset), EvidenceReader(provider.services, inventory, context)

    def write(self, account, findings):
        for data in self.services.values():
            data['findings'] = {}
        written = to_schema_1(Results(account, NO_RUN, findings=findings))['services']
        for finding in findings:
            data = self.services.setdefault(finding.service, {}).setdefault('findings', {})
            data[finding.rule_id] = self._complete(finding, written[finding.service]['findings'][finding.rule_id])

    def _complete(self, finding, written):
        rule = self.rules.get((finding.service, finding.rule_id)) or _unread_rule(finding)
        fields = {
            **{name: written[name] for name in OF_THE_ENGINE}, 'path': rule.path, 'service': rule.service,
            'dashboard_name': getattr(rule, 'dashboard_name', finding.service),
            **{name: getattr(rule, name, None) for name in OF_THE_RULE},
            **{name: getattr(rule, name) for name in IF_ANY if hasattr(rule, name)}}
        if 'item_keys' in written:
            fields['item_keys'] = written['item_keys']
        self._add_status(fields, finding, rule)
        add_policy_fields(fields, rule, self.ruleset)
        if fields['level'] == Level.REVIEW.value and fields.get('assessment_status') != 'incomplete':
            fields['assessment_status'] = 'review'  # A person decides, whatever gave the rule this level.
        fields['confidence_assessment'] = build_finding_confidence(rule, fields)
        fields['finding_cards'] = build_resource_cards(fields)
        return fields

    def _add_status(self, fields, finding, rule):
        try:
            evidence = self.evidence.read(rule, fields['items'])
        except Exception as error:
            console.print_exception(f'Failed to evaluate the evidence of {rule.filename}: {error}')
            self.context.record_collection_issue('failed', finding.service, 'RuleEvaluation')
            evidence = {'assessment_status': 'incomplete'}
        else:
            if evidence is not None:
                fields['evaluation_summary'] = evidence
        self._note_what_is_unknown(fields, finding)
        status = 'incomplete' if finding.lacks_data else (evidence or {}).get('assessment_status')
        if status in ('incomplete', 'not_applicable'):
            fields['assessment_status'] = status

    def _note_what_is_unknown(self, fields, finding):
        """The evidence names a resource and records its gap itself, so items in such a resource are not named again."""
        observations = (fields.get('evaluation_summary') or {}).get('observations') or []
        named = tuple(f'{seen["resource_path"]}.' for seen in observations if seen['outcome'] == 'unknown')
        unknown = [item for item in finding.with_outcome(Outcome.UNKNOWN) if not f'{path_of(item)}.'.startswith(named)]
        if unknown:
            fields['undetermined_items'] = sorted(map(path_of, unknown))
        for item in unknown:
            place = item.resource if isinstance(item.resource, Place) else item.resource.place
            region = place.region if place.region != GLOBAL and REGION.fullmatch(place.region or '') else None
            self.context.record_collection_issue('partial', finding.service, 'RuleEvidenceUnknown', region=region)
        for gap in set(finding.gaps) - set(self.inventory.gaps):
            self.context.record_collection_issue(gap.status.value, finding.service, gap.reason)
