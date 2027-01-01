"""The sections about what was read: scopes, missing evidence, objects, references, exceptions and declared reads."""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence

from piarun.contracts.azure import AzureDetails, ScopeRecord
from piarun.model import Gap, Results
from piarun.report.azure.markup import Markup, element, mark, table, together, values


Section = tuple[str, str, Markup]  # (anchor, title, content)


def coverage_sections(results: Results, details: AzureDetails | None) -> Iterator[Section]:
    yield 'gaps', 'Missing evidence', _gaps(results.inventory.gaps if details is None else _all_gaps(results, details))
    if details is not None:
        yield 'scopes', 'Scopes', _scopes(details.scopes)
        if details.rule_profile:
            yield 'profile', 'Rule profile', values(details.rule_profile)
        yield 'exceptions', 'Exceptions', _exceptions(details)
    yield 'objects', 'Collected objects', _objects(results)
    if details is not None:
        yield 'references', 'References between objects', _references(details)
        yield 'reads', 'Declared reads', _reads(details)


def _all_gaps(results: Results, details: AzureDetails) -> list[Gap]:
    """Those of the collection name their own subscription. The general list has others too, such as those of a replay."""
    found = {*details.selection_gaps, *(gap for scope in details.scopes for gap in scope.gaps)}
    known = {(gap.status, gap.reason, gap.operation) for gap in found}
    added = {gap for gap in results.inventory.gaps if (gap.status, gap.reason, gap.operation) not in known}
    return sorted(found | added, key=Gap.sort_key)


def _listed(names: Sequence[str], rows: Iterable[Sequence[object]], nothing: str) -> Markup:
    rows = list(rows)
    return table(names, rows) if rows else element('p', nothing)


def _gaps(gaps: Iterable[Gap]) -> Markup:
    return _listed(('Status', 'Reason', 'Read', 'Service', 'Region', 'Tenant or subscription'),
                   ((gap.status.value, element('code', gap.reason), element('code', gap.operation or ''),
                     gap.place.service or 'all', gap.place.region or '', gap.place.account) for gap in gaps),
                   'Every declared read was answered.')


def _scopes(scopes: Iterable[ScopeRecord]) -> Markup:
    def row(scope: ScopeRecord) -> tuple[object, ...]:
        notes = [mark('could not be verified', 'warning')] if not scope.verified else []
        notes += [mark('partly selected')] if scope.limited else []
        return (scope.kind, element('code', scope.id), together(notes), ', '.join(scope.services), len(scope.gaps),
                values(scope.observed) if scope.observed else '')

    names = ('Kind', 'Identifier', 'Notes', 'Services', 'Gaps of the collection', 'Observed')
    return _listed(names, map(row, scopes), 'No scope was assessed.')


def _exceptions(details: AzureDetails) -> Markup:
    """Also the entries that accept nothing, so that nobody takes them for applied."""
    return _listed(('Service', 'Rule', 'Entry', 'Accepts'), (
        (one.service, element('code', one.rule), element('code', one.entry),
         element('code', one.item) if one.item else mark(f'not applied: {one.reason}', 'warning'))
        for one in details.exceptions), 'No exception file was used.')


def _objects(results: Results) -> Markup:
    note = element('p', 'The results file beside this page has the complete collected configuration of every object.')
    rows = ((resource.ref.place.service, resource.ref.kind, resource.name or '', element('code', resource.ref.id),
             resource.ref.place.region) for resource in results.inventory.resources)
    listed = _listed(('Service', 'Kind', 'Name', 'Identifier', 'Region'), rows, 'No object was collected.')
    return together((note, _folded(f'{len(results.inventory.resources)} objects', listed)))


def _references(details: AzureDetails) -> Markup:
    note = element('p', 'A reference says what the configuration names. It proves neither reachability nor effective access.')
    rows = ((element('code', one.source), one.name, element('code', one.target_id), one.status) for one in details.references)
    listed = _listed(('From', 'Reference', 'To', 'Result'), rows, 'No declared reference was found.')
    disputed = [together((element('p', 'Two reads describe this object differently, so no rule used it: ',
                                  element('code', one.path)), values(one.properties))) for one in details.disputed]
    return together((note, _folded(f'{len(details.references)} references', listed), *disputed))


def _reads(details: AzureDetails) -> Markup:
    rows = ((element('code', one.key), one.version, element('code', one.permission), 'yes' if one.enabled else 'no, optional')
            for one in details.reads)
    return _folded(f'{len(details.reads)} reads', _listed(('Read', 'API version', 'Permission', 'Enabled'), rows, 'None.'))


def _folded(title: str, inside: Markup) -> Markup:
    return element('details', element('summary', title), inside)
