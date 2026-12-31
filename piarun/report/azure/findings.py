"""The section about findings: what is flagged, unknown and accepted, with the evidence."""
from __future__ import annotations

from collections.abc import Iterator, Mapping

from piarun.model import CheckedItem, Finding, FindingStatus, Outcome, Place, Resource, ResourceRef, Results
from piarun.report.azure.markup import Markup, element, link, mark, table, text, together, values


ORDER = tuple(FindingStatus)
LEVELS = {'danger': 0, 'warning': 1, 'review': 2}
SHOWN = {FindingStatus.FLAGGED: 'flagged', FindingStatus.INCOMPLETE: 'incomplete', FindingStatus.REVIEW: 'for review',
         FindingStatus.EXCEPTED: 'accepted', FindingStatus.SECURE: 'no issue found',
         FindingStatus.NOT_APPLICABLE: 'nothing to check'}


def findings_section(results: Results) -> Markup:
    known = {resource.ref: resource for resource in results.inventory.resources}
    ordered = sorted(results.findings, key=lambda one: (
        ORDER.index(one.status), LEVELS[one.level.value], one.service, one.rule_id))
    return element('section', element('h2', 'Findings'), _overview(ordered), *(_finding(one, known) for one in ordered),
                   id='findings')


def _overview(findings: list[Finding]) -> Markup:
    rows = ((SHOWN[status], sum(one.status is status for one in findings)) for status in ORDER)
    return table(('Result', 'Rules'), rows)


def _finding(finding: Finding, known: Mapping[ResourceRef, Resource]) -> Markup:
    numbers, status = finding.numbers, finding.status
    kind = finding.level.value if status is FindingStatus.FLAGGED else status.value
    title = element('summary', mark(SHOWN[status], kind), mark(finding.level.value, finding.level.value),
                    element('h3', finding.text.title), f' {numbers.flagged} flagged, {numbers.unknown} unknown, '
                    f'{numbers.excepted} accepted, {numbers.checked} checked')
    parts = [element('p', element('code', f'{finding.service} / {finding.rule_id}'))]
    if finding.lacks_data:
        parts.append(element('p', 'Evidence is missing, so this result does not cover everything. ', _reasons(finding),
                             class_='notice'))
    for name, words in (('Why it matters', finding.text.rationale), ('What to do', finding.text.remediation)):
        if words:
            parts.append(element('p', element('strong', f'{name}: '), words))
    for name, items in (('Flagged', finding.flagged), ('Unknown', finding.with_outcome(Outcome.UNKNOWN)),
                        ('Accepted by an exception, still insecure', finding.excepted)):
        if items:
            parts += [element('h4', f'{name} ({len(items)})'), _items(items, known)]
    if finding.text.references:
        parts.append(element('ul', *(element('li', link(address)) for address in finding.text.references)))
    return element('details', title, *parts, open='' if status is FindingStatus.FLAGGED else None)


def _reasons(finding: Finding) -> Markup:
    reasons = sorted({f'{gap.status.value}: {gap.reason}' + (f' ({gap.operation})' if gap.operation else '')
                      for gap in finding.gaps})
    return element('code', '; '.join(reasons)) if reasons else Markup('')


def _items(items: tuple[CheckedItem, ...], known: Mapping[ResourceRef, Resource]) -> Markup:
    return table(('Object', 'Place', 'Observed'), ((_object(item, known), _place(item.resource), _evidence(item))
                                                  for item in items))


def _object(item: CheckedItem, known: Mapping[ResourceRef, Resource]) -> Markup:
    """Its name, its complete identifier, and the tags of the object or of the one around it."""
    ref = item.resource
    if isinstance(ref, Place):
        return element('strong', ref.service or 'whole account')
    owners = [known[one] for one in (ref, *_around(ref)) if one in known]
    name = next((one.name for one in owners if one.name), ref.kind)
    tags = next((one.tags for one in owners if one.tags), None)
    parts: list[object] = [element('strong', name), ' ', element('span', ref.kind, class_='quiet'),
                           element('div', element('code', ref.id))]
    if item.setting:
        parts.append(element('div', 'Setting: ', element('code', item.setting)))
    if tags:
        parts.append(element('div', 'Tags: ', ', '.join(f'{key}={value}' for key, value in sorted(tags.items()))))
    return together(parts)


def _around(ref: ResourceRef) -> Iterator[ResourceRef]:
    within = ref.within
    while len(within) >= 2:
        yield ResourceRef(ref.place, within[-2], within[-1], within[:-2])
        within = within[:-2]


def _place(ref: ResourceRef | Place) -> Markup:
    place = ref if isinstance(ref, Place) else ref.place
    names = (*ref.within, ref.kind, ref.id) if isinstance(ref, ResourceRef) else ()
    scope = f'subscription {names[1]}' if names[:1] == ('subscriptions',) else f'tenant {place.account}'
    return together((element('div', scope), element('div', place.region or '', class_='quiet')))


def _evidence(item: CheckedItem) -> Markup:
    if item.evidence is None:
        return text('No observed value was recorded.')
    return together((element('span', item.evidence.source, class_='quiet'), values(item.evidence.values)))
