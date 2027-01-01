"""The gate for the look of the report: what it demands and what it says. The comparison itself needs a browser and proves
itself in each run of the gate; see tools/appearance/planted.py."""
import base64
import hashlib
import io
import json
import re
import zipfile

import pytest

from tools import ci_downloads, verify_report_appearance as gate
from tools.appearance import compare, data, environment, planted, views
from tools.appearance.views import DATA, THEMES, VIEWS, WIDTHS, expected_images, image_name


class FakePage:
    """Answers like the comparison in the browser."""

    def __init__(self, answer):
        self.answer = answer

    def evaluate(self, _script, _arguments):
        return self.answer


class FakeWindow:
    """A page of a given size in a window, which is asked for pictures."""

    def __init__(self, size, scroll_box):
        self.viewport_size = {'width': 390, 'height': views.HEIGHT}
        self.size, self.scroll_box, self.kept = size, scroll_box, []

    def evaluate(self, script):
        if script == views.KEEP_SIZES:
            return self.kept.append(self.viewport_size['height'])
        return {views.TABLE_IN_A_SCROLL_BOX: self.scroll_box, views.PAGE_SIZE: self.size}[script]

    def evaluate_handle(self, script):
        assert script == views.SIZES and self.viewport_size['height'] == views.HEIGHT, 'measured before the window grows'
        return self

    def set_viewport_size(self, size):
        self.viewport_size = size

    def screenshot(self, **_options):
        return b'%d' % self.viewport_size['height']

    def wait_for_timeout(self, _milliseconds):
        pass

    def dispose(self):
        pass


def run_gate(monkeypatch, tmp_path, problems=None, unproved=(), arguments=()):
    monkeypatch.setattr(gate, 'IMAGES', tmp_path / 'images')
    monkeypatch.setattr(gate, 'check', lambda folder: (problems or {}, list(unproved)))
    (tmp_path / 'images').mkdir(exist_ok=True)
    return gate.main(['--browser', str(tmp_path), *arguments])


def test_every_view_has_both_themes_and_three_widths():
    assert (set(THEMES), set(WIDTHS)) == ({'dark', 'light'}, {1440, 768, 390})
    assert len(expected_images()) == len(VIEWS) * 6
    assert image_name('dashboard', 'dark', 390) in expected_images()


@pytest.mark.parametrize('size, scroll_box, view, height', [
    ([390, 2215], True, 'history', b'2215'),  # The window holds the whole page, so a sticky header has one place only.
    ([390, 500], True, 'history', b'900'),
    ([390, 2215], False, 'history', b'900'),
    ([390, 2215], True, 'dialog', b'900'),  # Only the screen.
])
def test_the_window_holds_a_page_with_a_table_in_a_scroll_box(size, scroll_box, view, height):
    page = FakeWindow(size, scroll_box)
    assert views.photograph(page, VIEWS[view]) == height
    assert page.kept == ([int(height)] if scroll_box and view == 'history' else []), '100vh keeps its height'


def test_a_page_that_does_not_fit_into_the_window_is_not_photographed():
    with pytest.raises(RuntimeError, match='400x1000 pixels does not fit'):
        views.photograph(FakeWindow([400, 1000], True), VIEWS['history'])


def test_equal_images_give_no_difference():
    assert compare.difference(None, b'same', b'same') is None  # Not even a browser is asked.
    assert compare.difference(FakePage({'count': 0, 'sizes': [1, 1, 1, 1]}), b'a', b'b') is None


def test_a_difference_says_how_much_and_where():
    sheet = base64.b64encode(b'picture').decode()
    found = {'count': 1234, 'sizes': [1440, 900, 1440, 950], 'box': [10, 20, 30, 40], 'sheet': sheet}
    result = compare.difference(FakePage(found), b'a', b'b')
    assert result.text == 'size 1440x950 instead of 1440x900, 1,234 pixels differ, all in the area 30x40 at 10,20'
    assert result.sheet == b'picture'


def test_the_message_names_view_theme_and_width(monkeypatch, tmp_path, capsys):
    where = gate.place('dashboard', 'light', 768)
    problem = gate.judge(where, b'old', b'new', lambda *_: compare.Difference('3 pixels differ', b'sheet'))
    output = tmp_path / 'output'
    arguments = ['--output', str(output)]
    assert run_gate(monkeypatch, tmp_path, {'dashboard-light-768.png': problem}, arguments=arguments) == 1
    assert 'APPEARANCE FAILED: view dashboard, light theme, 768 px: 3 pixels differ' in capsys.readouterr().out
    assert (output / 'new/dashboard-light-768.png').read_bytes() == b'new'
    assert (output / 'differences/dashboard-light-768.png').read_bytes() == b'sheet'
    assert run_gate(monkeypatch, tmp_path, arguments=arguments) == 0
    assert not list(output.rglob('*.png')), 'images of the earlier run are left'


def test_a_missing_image_fails():
    problem = gate.judge('view x', None, b'new', compare=None)
    assert (str(problem), problem.image) == ('view x: there is no reference image', b'new')
    assert gate.judge('view x', b'old', b'new', lambda *_: None) is None


def test_an_image_without_a_view_fails(monkeypatch, tmp_path, capsys):
    assert run_gate(monkeypatch, tmp_path) == 0
    (tmp_path / 'images/former-dark-390.png').write_bytes(b'')
    assert run_gate(monkeypatch, tmp_path) == 1
    assert 'former-dark-390.png: no view uses it' in capsys.readouterr().out


def test_a_failed_self_test_fails_the_gate(monkeypatch, tmp_path, capsys):
    assert run_gate(monkeypatch, tmp_path, unproved=['self-test: a missing icon was not found']) == 1
    assert run_gate(monkeypatch, tmp_path, unproved=['self-test: x'], arguments=['--update']) == 1
    assert 'a missing icon was not found' in capsys.readouterr().out


def test_the_self_test_wants_equal_runs_and_every_planted_change():
    def differs(first, second):
        return None if first == second else compare.Difference('1 pixels differ', b'')
    assert {'a changed colour', 'a moved element', 'a missing icon'} == set(planted.CHANGES)
    assert planted.verdicts(b'a', b'a', {'a missing icon': b'b'}, differs) == []
    assert planted.verdicts(b'a', b'b', {}, differs) == ['self-test: two equal runs differ: 1 pixels differ']
    assert planted.verdicts(b'a', b'a', {'a missing icon': b'a'}, differs) == ['self-test: a missing icon was not found']


def test_an_update_replaces_and_deletes_images_but_not_failures(monkeypatch, tmp_path):
    images = tmp_path / 'images'
    images.mkdir()
    (images / 'former-dark-390.png').write_bytes(b'')
    changed = {'dashboard-dark-390.png': gate.Problem('view dashboard', 'differs', b'new')}
    assert run_gate(monkeypatch, tmp_path, changed, arguments=['--update']) == 0
    assert {path.name: path.read_bytes() for path in images.iterdir()} == {'dashboard-dark-390.png': b'new'}
    unopened = {'dashboard-dark-390.png': gate.Problem('view dashboard', 'not compared: timeout')}
    assert run_gate(monkeypatch, tmp_path, unopened, arguments=['--update']) == 1


def test_a_missing_browser_fails_and_no_other_is_used(tmp_path):
    with pytest.raises(RuntimeError, match='The fixed browser .* is missing'):
        gate.main(['--browser', str(tmp_path)])


def test_the_browser_belongs_to_the_pinned_playwright():
    pinned = (environment.ROOT / 'tests/requirements-offline.txt').read_text(encoding='utf-8')
    assert f'playwright=={environment.PLAYWRIGHT}\n' in pinned, 'a new Playwright release needs its browser and new images'
    assert re.fullmatch('[0-9a-f]{64}', environment.BROWSER_SHA256)


def test_only_the_expected_fonts_are_used(monkeypatch, tmp_path):
    source = tmp_path / 'source'
    source.mkdir()
    monkeypatch.setattr(environment, 'FONTS', {'a.ttf': hashlib.sha256(b'font').hexdigest()})
    with pytest.raises(RuntimeError, match='A font is missing'):
        environment.prepare_fonts(tmp_path / 'work', source)
    (source / 'a.ttf').write_bytes(b'another version')
    with pytest.raises(RuntimeError, match='not the version'):
        environment.prepare_fonts(tmp_path / 'work', source)
    (source / 'a.ttf').write_bytes(b'font')
    settings = environment.prepare_fonts(tmp_path / 'work', source).read_text(encoding='utf-8')
    assert str(tmp_path / 'work' / 'fonts') in settings and '/usr/share' not in settings


def test_a_download_with_another_digest_is_refused(monkeypatch, tmp_path):
    monkeypatch.setattr(ci_downloads.urllib.request, 'urlopen', lambda url, timeout: io.BytesIO(b'content'))
    target = tmp_path / 'file'
    with pytest.raises(RuntimeError, match='the SHA-256 is'):
        ci_downloads.fetch('https://example.invalid/file', '0' * 64, target)
    assert not target.exists()
    assert ci_downloads.fetch('https://example.invalid/file', hashlib.sha256(b'content').hexdigest(), target) == target


def test_unpacked_programs_can_run(tmp_path):
    with zipfile.ZipFile(tmp_path / 'a.zip', 'w') as archive:
        member = zipfile.ZipInfo('folder/program')
        member.external_attr = 0o755 << 16
        archive.writestr(member, b'#!')
    ci_downloads.unpack(tmp_path / 'a.zip', tmp_path)
    assert (tmp_path / 'folder/program').stat().st_mode & 0o600 == 0o600


def test_the_fixed_report_is_synthetic_and_fills_the_pages(tmp_path):
    texts = ''.join(path.read_text(encoding='utf-8') for path in DATA.glob('*.json'))
    assert set(re.findall(r'(?<![\d.])\d{12}(?![\d.])', texts)) == {'000000000000'}
    results = json.loads(data.RESULTS.read_text(encoding='utf-8'))
    assert results['services']['elbv2']['external_attack_surface'] and results['collection_status']['coverage_matrix']['rows']
    page = data.write_report(tmp_path)
    assert page.is_file() and 'elbv2' in next(tmp_path.glob('scoutsuite-results/scoutsuite_results_*')).read_text('utf-8')
