"""Smoke-test escaped candidate report evidence in a local, offline Chromium."""

from html import escape
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from playwright.sync_api import sync_playwright


_HOSTILE = '<img src="https://external.invalid/pixel" onerror="window.payloadExecuted=true"> & </script>'


def _snapshots(folder):
    from piarun.contracts import read_javascript, read_sqlite, schema_1, write_javascript, write_sqlite
    from piarun.model import CheckedItem, Evidence, Finding, Level, Outcome, Place, Results, RuleText, Run
    from tests.pci_10a_schema1_candidate import read_candidate, write_candidate

    account = Place('kubernetes', 'synthetic')
    service = Place('kubernetes', account.account, 'cluster', 'global')
    checks = tuple(CheckedItem(service, Outcome.UNKNOWN, Evidence({'observed': text}, 'synthetic'), 'version', name)
                   for name, text in (('helper', _HOSTILE), ('sidecar', 'synthetic version evidence')))
    finding = Finding('cluster', 'KSPM-test', Level.WARNING, RuleText('Projected version'), checks)
    results = Results(account, Run('2026-12-30', '1', 'candidate'), ('cluster',), findings=(finding,))
    codecs = (('evidence.js', write_javascript, read_javascript), ('evidence.sqlite', write_sqlite, read_sqlite))
    with patch.multiple(schema_1, read_finding=read_candidate, write_finding=write_candidate):
        for name, write, read in codecs:
            path = folder / name
            write(path, results)
            saved, = read(path).results.findings
            assert saved.numbers.unknown == 2
            yield tuple((item.key, item.evidence.values['observed']) for item in saved.items)


def _check(page, observations):
    rows = ''.join(f'<tr><th>{escape(name)}</th><td>{escape(value)}</td></tr>' for name, value in observations)
    page.set_content(f'<meta http-equiv="Content-Security-Policy" content="default-src \'none\'">'
                     f'<table aria-label="Projected evidence"><tbody>{rows}</tbody></table>')
    assert page.get_by_role('row', name=f'helper {_HOSTILE}').count() == 1
    assert page.get_by_role('row', name='sidecar synthetic version evidence').count() == 1
    assert page.locator('img, script').count() == 0
    assert not page.evaluate('Boolean(window.payloadExecuted)')


def verify():
    with TemporaryDirectory(prefix='piarun-kspm-browser-') as folder, sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=[
            '--disable-background-networking', '--disable-component-update',
            '--host-resolver-rules=MAP * ~NOTFOUND', '--proxy-server=http://127.0.0.1:9',
        ])
        try:
            with browser.new_context(offline=True, service_workers='block') as context:
                context.route('**/*', lambda route: route.abort())
                attempted = []
                context.on('request', lambda request: attempted.append(request.url))
                page = context.new_page()
                for observations in _snapshots(Path(folder)):
                    _check(page, observations)
                assert not attempted, 'Escaped evidence attempted a browser request'
            print(f'Isolated Chromium {browser.version}: escaped evidence verified after both report codec round trips.')
        finally:
            browser.close()


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    verify()
