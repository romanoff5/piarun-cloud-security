"""The page of a report: which files it names, in which order, and writing it all or not at all."""
from html.parser import HTMLParser
import os
import shutil
from urllib.parse import unquote

import pytest

from piarun.report import page, resource_types
from piarun.report.page import OldPages, page_text, write_page
from piarun.report.scan_files import Format, ScanFiles


# Names that Windows and Linux both allow for a file.
NAMES = ['demo', 'a b', 'a&amp;b', "it's", '100%25', 'a#b', 'ä', '$styles', '${x}', '$$', 'x;y=1', "' onload='x"]
# It changes the theme by another file. They go with its frame in step 9 of ticket 41.
ONLY_IN_TODAYS_REPORT = {'css/scoutsuite-dark.css', 'css/scoutsuite-light.css'}
OLD = OldPages(('inc-old/a.css',), ('inc-old/b.js', 'inc-old/c.js'), '<template id="old">$stored ${scripts} {{x}}</template>')


class Elements(HTMLParser):
    """Every start tag with its attributes, and the text inside script and style elements."""

    def __init__(self, text):
        super().__init__()
        self.found, self.inline = [], []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.found.append((tag, dict(attrs)))

    def handle_data(self, data):
        if self.cdata_elem in ('script', 'style') and data.strip():
            self.inline.append(data)

    def of(self, tag):
        return [attributes for name, attributes in self.found if name == tag]


def scripts(text):
    return [unquote(attributes['src']) for attributes in Elements(text).of('script')]


@pytest.fixture
def viewer(tmp_path, monkeypatch):
    """A viewer with one style and two scripts."""
    source = tmp_path / 'source'
    for name in (page.ICON, 'css/one.css', 'js/one.js', 'js/two.js'):
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_bytes(f'/* {name} */\r\n'.encode())
    (source / page.TEMPLATE).write_bytes((page.SOURCE / page.TEMPLATE).read_bytes())
    monkeypatch.setattr(page, 'SOURCE', source)
    monkeypatch.setattr(page, 'STYLES', ('css/one.css',))
    monkeypatch.setattr(page, 'SCRIPTS', ('js/one.js', 'js/two.js'))
    return source


def contents(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob('*') if path.is_file()}


@pytest.fixture
def files(tmp_path):
    (tmp_path / 'report').mkdir()
    return ScanFiles(tmp_path / 'report', 'demo')


def test_the_page_and_its_files(viewer, files):
    assert write_page(files) == files.folder / 'demo.html'
    assert set(contents(files.folder)) == {
        'demo.html', 'inc-piarun/favicon.ico', 'inc-piarun/css/one.css', 'inc-piarun/js/one.js', 'inc-piarun/js/resource_types.js',
        'inc-piarun/js/two.js'}
    made = {page.RESOURCE_TYPES: resource_types.script()}
    assert contents(files.folder / 'inc-piarun') == made | {
        name: content for name, content in contents(viewer).items() if name != page.TEMPLATE}


def test_order_of_data_old_pages_and_viewer(viewer, files):
    text = page_text(files, OLD)
    assert scripts(text) == [
        'scoutsuite-results/scoutsuite_results_demo.js', 'scoutsuite-results/scoutsuite_exceptions_demo.js',
        'inc-old/b.js', 'inc-old/c.js', 'inc-piarun/js/resource_types.js', 'inc-piarun/js/one.js', 'inc-piarun/js/two.js']
    assert all('defer' in attributes for attributes in Elements(text).of('script'))
    styles = [link['href'] for link in Elements(text).of('link') if link['rel'] == 'stylesheet']
    assert styles == [page.STATUS_GLYPHS, 'inc-old/a.css', 'inc-piarun/css/one.css']


def test_the_markup_of_old_pages_is_not_changed(viewer, files):
    assert OLD.markup in page_text(files, OLD)


@pytest.mark.parametrize('stored, results', [(Format.JAVASCRIPT, True), (Format.SQLITE, False)])
def test_a_database_is_not_a_script(files, stored, results):
    text = page_text(ScanFiles(files.folder, 'demo', stored))
    assert ('scoutsuite-results/scoutsuite_results_demo.js' in scripts(text)) is results
    assert ('scoutsuite-results/scoutsuite_exceptions_demo.js' in scripts(text)) is results
    assert '.db' not in ''.join(scripts(text))
    assert Elements(text).of('html') == [{'lang': 'en', 'data-results': stored.value, 'data-theme': 'dark'}]


@pytest.mark.parametrize('name', NAMES)
def test_any_name_leads_to_its_files_and_adds_nothing(files, name):
    odd = ScanFiles(files.folder, name)
    text = page_text(odd)
    assert scripts(text)[:2] == [path.relative_to(files.folder).as_posix() for path in (odd.results, odd.exceptions)]
    assert [tag for tag, _ in Elements(text).found] == [tag for tag, _ in Elements(page_text(files)).found]
    assert write_page(odd).name == f'{name}.html'


def test_no_code_in_the_page_and_no_other_server(files):
    elements = Elements(page_text(files))
    addresses = [value for _, attributes in elements.found for key, value in attributes.items() if key in ('src', 'href')]
    assert elements.inline == [] and addresses
    assert not [address for address in addresses if ':' in address or address.startswith('/')]
    assert not [key for _, attributes in elements.found for key in attributes if key.startswith('on') or key == 'style']


def test_the_notice_of_the_license_is_on_the_page(files):
    text = ' '.join(page_text(files).split())
    assert 'Based on Scout Suite, copyright NCC Group and contributors, GNU GPL version 2.' in text
    assert {'inc-scoutsuite/licenses/GPL-2.0.txt', 'inc-scoutsuite/licenses/NOTICE.txt'} <= {
        link['href'] for link in Elements(text).of('a')}


def test_every_file_of_the_viewer_is_used():
    """A style or script that the page does not name would be forgotten in each report."""
    there = {path.relative_to(page.SOURCE).as_posix() for path in page.SOURCE.rglob('*') if path.is_file()}
    assert there - ONLY_IN_TODAYS_REPORT == {page.TEMPLATE, page.ICON, *page.STYLES, *page.SCRIPTS}


@pytest.mark.parametrize('earlier', [False, True])
@pytest.mark.parametrize('failure', [
    (os, 'fsync', 1), *((shutil, 'copyfile', number) for number in range(1, 5)), *((os, 'replace', number) for number in range(1, 7))],
    ids=lambda failure: f'{failure[1]} {failure[2]}')
def test_a_failure_leaves_what_was_there(viewer, files, monkeypatch, earlier, failure):
    module, step, number = failure
    if earlier:
        write_page(files)
    before, original, calls = contents(files.folder), getattr(module, step), []
    (viewer / 'js/one.js').write_bytes(b'new')

    def fails_once(*arguments):
        calls.append(arguments)
        if len(calls) == number:
            raise OSError(28, 'No space left on device')
        return original(*arguments)

    monkeypatch.setattr(module, step, fails_once)
    with pytest.raises(OSError, match='No space left'):
        write_page(files, OLD)
    assert len(calls) >= number and contents(files.folder) == before


def test_writing_waits_for_the_disk_once(files, monkeypatch):
    """For the page. One wait for each file of the viewer made a scan seconds slower where the disk is slow."""
    waits = []
    monkeypatch.setattr(os, 'fsync', waits.append)
    write_page(files)
    assert len(contents(files.folder)) > 20 and len(waits) == 1


def test_two_reports_share_the_files_of_the_viewer(viewer, files):
    write_page(files)
    first = contents(files.folder)
    write_page(ScanFiles(files.folder, 'other'))
    assert {name: content for name, content in contents(files.folder).items() if name != 'other.html'} == first
