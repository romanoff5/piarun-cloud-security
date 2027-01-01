"""Our own styles and scripts are in piarun. Today's report still has them beside its page, and everything it asks for."""
import re

import pytest

from ScoutSuite.bridge import viewer_files
from ScoutSuite.output.html import HTMLReport
from tests.fixtures import ROOT


OLD = ROOT / 'ScoutSuite/output/data'
IMPORT = re.compile(r'@import url\("\./([\w-]+\.css)"\);')


@pytest.fixture(scope='module')
def assets(tmp_path_factory):
    folder = tmp_path_factory.mktemp('report')
    HTMLReport('synthetic', str(folder)).prepare_html_report_dir()
    return folder


@pytest.mark.parametrize('source, target', viewer_files.FILES.items())
def test_a_report_has_each_file_as_it_is_in_piarun(assets, source, target):
    assert (assets / 'inc-scoutsuite' / target).read_bytes() == (viewer_files.SOURCE / source).read_bytes()


def test_no_file_is_in_both_places():
    """Otherwise one would silently replace the other in a report."""
    assert [name for name in viewer_files.FILES.values() if (OLD / 'inc-scoutsuite' / name).exists()] == []


def test_every_imported_style_is_there_and_every_style_is_used(assets):
    css = assets / 'inc-scoutsuite/css'
    imported = IMPORT.findall((css / 'scoutsuite.css').read_text(encoding='utf-8'))
    themes = ['scoutsuite-dark.css', 'scoutsuite-light.css']  # The page and its switch load these.
    assert sorted([*imported, *themes, 'scoutsuite.css']) == sorted(path.name for path in css.iterdir())
    assert len(set(imported)) == len(imported)


def test_every_file_that_the_page_names_is_there(assets):
    page = (OLD / 'html/report.html').read_text(encoding='utf-8')
    named = re.findall(r'(?:src|href)="(inc-[^"]+)"', page)
    assert named and [name for name in named if not (assets / name).is_file()] == []


def test_the_page_loads_its_own_part_of_the_navigation_after_the_one_from_piarun():
    page = (OLD / 'html/report.html').read_text(encoding='utf-8')
    assert 0 < page.index('inc-scoutsuite/navigation.js') < page.index('inc-scoutsuite/old_frame.js')


def test_a_missing_file_is_an_error(tmp_path, monkeypatch):
    monkeypatch.setattr(viewer_files, 'SOURCE', tmp_path / 'nothing')
    (tmp_path / 'css').mkdir()
    with pytest.raises(FileNotFoundError):
        viewer_files.copy_viewer_files(tmp_path)
