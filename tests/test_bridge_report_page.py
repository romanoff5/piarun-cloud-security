"""The former pages in the page of piarun.report. tools/verify_old_pages.py opens them in a browser."""
import os
import re

import pytest

from ScoutSuite.bridge import report_page
from ScoutSuite.output.html import HTMLReport, ScoutReport
from piarun.report.scan_files import Format


PROVIDERS = ('aliyun', 'aws', 'azure', 'do', 'gcp', 'kubernetes', 'oci')
FORMER_FRAME = ('theme.js', 'old_frame.js', 'navigation.js', 'scan_history.js')
RESULTS = {'provider_code': 'aws', 'provider_name': '</script><script>hostile()</script>', 'services': {}, 'metadata': {},
           'last_run': {'summary': {}}, 'account_id': '000000000000',
           'collection_status': {'status': 'partial', 'complete': False, 'issues': []}}


@pytest.fixture(scope='module')
def assets(tmp_path_factory):
    folder = tmp_path_factory.mktemp('report')
    HTMLReport('synthetic', str(folder)).prepare_html_report_dir()
    return folder


def all_files(old):
    return [*old.styles, *old.scripts, *re.findall(r'(?:src|href)="(inc-[^"]+)"', old.markup)]


@pytest.mark.parametrize('stored', Format)
@pytest.mark.parametrize('provider', PROVIDERS)
def test_every_file_that_the_old_pages_need_is_beside_the_page(assets, provider, stored):
    named = all_files(report_page.old_pages(provider, stored))
    assert [name for name in named if not (assets / name).is_file()] == []
    assert len(set(named)) == len(named)


@pytest.mark.parametrize('provider', PROVIDERS)
def test_every_template_is_there_once_and_no_other_provider(provider):
    markup = report_page.old_pages(provider, Format.JAVASCRIPT).markup
    folders = [report_page.HTML / kind / part for kind in ('partials', 'summaries') for part in ('', provider)]
    expected = {path.name for folder in folders for path in folder.glob('*.html')} - report_page.LEFT_OUT
    texts = [path.read_text(encoding='utf-8') for folder in folders for path in folder.glob('*.html')
             if path.name in expected]
    assert len(texts) > 5 and [text[:80] for text in texts if markup.count(text) != 1] == []
    others = {path.read_text(encoding='utf-8') for other in PROVIDERS if other != provider
              for path in (report_page.HTML / 'partials' / other).glob('*.html')}
    assert [text[:80] for text in others - set(texts) if text in markup] == []


def test_the_parts_that_are_left_out_exist():
    """Otherwise a renamed file would bring a part of the former frame back."""
    assert all((report_page.HTML / 'partials' / name).is_file() for name in report_page.LEFT_OUT)


def test_nothing_of_the_former_frame_is_loaded():
    names = [name.rpartition('/')[2] for name in all_files(report_page.old_pages('aws', Format.SQLITE))]
    assert not set(FORMER_FRAME) & set(names) and 'scoutsuite.css' not in names


def test_only_results_in_a_database_get_the_script_for_the_report_server():
    markup = {stored: report_page.old_pages('aws', stored).markup for stored in Format}
    assert 'sqlite.js' in markup[Format.SQLITE] and 'id="sqlite_format"' in markup[Format.SQLITE]
    assert 'sqlite.js' not in markup[Format.JAVASCRIPT] and 'id="json_format"' in markup[Format.JAVASCRIPT]


def save(folder):
    ScoutReport('aws', 'synthetic', str(folder), 'json').save(RESULTS, {}, force_write=True)
    return (folder / 'synthetic.html').read_text(encoding='utf-8')


def test_the_switch_decides_which_page_a_scan_writes(tmp_path, monkeypatch):
    monkeypatch.setattr(report_page, 'NEW_FRAME', False)
    former = save(tmp_path / 'former')
    monkeypatch.setattr(report_page, 'NEW_FRAME', True)
    new = save(tmp_path / 'new')
    assert 'old_frame.js' in former and 'old_pages.js' not in former
    assert 'old_pages.js' in new and 'old_frame.js' not in new and 'hostile()' not in new


@pytest.mark.parametrize('new', [False, True])
def test_a_scan_waits_for_the_disk_only_for_its_own_files(tmp_path, monkeypatch, new):
    """Results, exceptions and the page. The number must not grow with the files of the package."""
    waits = []
    monkeypatch.setattr(report_page, 'NEW_FRAME', new)
    monkeypatch.setattr(os, 'fsync', waits.append)
    save(tmp_path)
    assert len(waits) == 3


def test_an_existing_page_stays_if_the_user_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(report_page, 'NEW_FRAME', True)
    monkeypatch.setattr('ScoutSuite.output.html.prompt_for_overwrite', lambda path, force: False)
    (tmp_path / 'synthetic.html').write_text('kept', encoding='utf-8')
    report = ScoutReport('aws', 'synthetic', str(tmp_path), 'json')
    report.create_html_report(False)
    assert (tmp_path / 'synthetic.html').read_text(encoding='utf-8') == 'kept'
