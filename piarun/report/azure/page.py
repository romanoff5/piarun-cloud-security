"""Puts the page together and writes it."""
from __future__ import annotations

import base64
import dataclasses
import hashlib
from pathlib import Path

from piarun.contracts.azure import AzureDetails
from piarun.contracts.files import replace_file
from piarun.model import Results
from piarun.report.azure.coverage import coverage_sections
from piarun.report.azure.findings import findings_section
from piarun.report.azure.markup import Markup, element
from piarun.report.azure.style import STYLE


POLICY = "default-src 'none'; style-src 'sha256-{}'; base-uri 'none'; form-action 'none'"


@dataclasses.dataclass(frozen=True, slots=True)
class AzurePage:
    """See piarun.report.Report. details: None for results without the additional field of this route."""

    name: str = 'report'
    details: AzureDetails | None = None

    def write(self, results: Results, folder: Path) -> tuple[Path, ...]:
        path, content = folder / f'{self.name}.html', self.render(results).encode('utf-8')
        replace_file(path, lambda target: _write(target, content))
        return (path,)

    def render(self, results: Results) -> str:
        sections = list(coverage_sections(results, self.details))
        title = f'Azure report of {results.account.account}'
        links = [('findings', 'Findings'), *((anchor, name) for anchor, name, _ in sections)]
        body = element(
            'body', element('a', 'Skip to findings', href='#findings', class_='skip'),
            element('header', element('h1', title), self._run(results), _completeness(results)),
            element('nav', *(element('a', name, href=f'#{anchor}') for anchor, name in links), aria_label='Sections'),
            element('main', findings_section(results),
                    *(element('section', element('h2', name), content, id=anchor) for anchor, name, content in sections)))
        return f'<!DOCTYPE html>\n{element("html", _head(title), body, lang="en")}\n'

    def _run(self, results: Results) -> Markup:
        run = results.run
        rows = [('Collected', run.time), ('Version', run.version), ('Rules', run.ruleset),
                ('Services', ', '.join(results.services))]
        if self.details is not None and self.details.replayed:
            rows.append(('Evaluated', 'again, over the saved evidence of that time'))
        if self.details is not None and (profile := self.details.rule_profile):
            rows.append(('Rule profile', f'{profile["name"]}, version {profile["version"]}'))
        return element('dl', *(part for name, value in rows for part in (element('dt', name), element('dd', value))))


def _head(title: str) -> Markup:
    digest = base64.b64encode(hashlib.sha256(STYLE.encode('utf-8')).digest()).decode('ascii')
    policy = Markup(f'<meta http-equiv="Content-Security-Policy" content="{POLICY.format(digest)}">')
    plain = Markup('<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                   '<meta name="referrer" content="no-referrer">')
    return element('head', plain, policy, element('title', title), Markup(f'<style>{STYLE}</style>'))


def _completeness(results: Results) -> Markup:
    if results.is_complete:
        return element('p', 'Everything that was selected could be read.')
    return element('p', element('strong', 'This assessment is incomplete. '), 'A rule without a flagged item does not prove '
                   'that everything is secure. See ', element('a', 'missing evidence', href='#gaps'), '.', class_='notice')


def _write(target: Path, content: bytes) -> None:
    target.write_bytes(content)
    if target.stat().st_size != len(content):
        raise OSError(f'{target.name} was not written completely')


__all__ = ['AzurePage']
