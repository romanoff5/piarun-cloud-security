"""License texts and notices are complete in the repository, in the package lists and in every generated report."""
import re
import tomllib
import zipfile

import pytest

from tests.contract import adapter_current as scanner
from tests.contract.aws_account import SyntheticAccount
from tests.fixtures import ROOT


LICENSES = 'inc-scoutsuite/licenses'
BUNDLED = {'inc-bootstrap': 'Bootstrap', 'inc-fontawesome': 'Font Awesome Free', 'inc-handlebars': 'Handlebars',
           'inc-jquery': 'jQuery'}


def text(path):
    return ' '.join((ROOT / path).read_text(encoding='utf-8').split())


@pytest.mark.parametrize('result_format, extension', [('json', 'js'), ('sqlite', 'db')])
def test_a_report_brings_its_license_and_notices(tmp_path, result_format, extension):
    run = scanner.scan_aws(SyntheticAccount({}), ['sqs'], tmp_path, result_format=result_format)
    assert run.results_file(extension)
    page, = tmp_path.glob('*.html')
    links = re.findall(rf'href="({LICENSES}/[^"]+)"', page.read_text(encoding='utf-8'))
    assert {link.rpartition('/')[2] for link in links} == {'GPL-2.0.txt', 'NOTICE.txt'}
    assert {path.name for path in (tmp_path / LICENSES).iterdir()} == {'GPL-2.0.txt', 'NOTICE.txt', 'OFL-1.1.txt'}
    license_text = (ROOT / 'LICENSE').read_text(encoding='utf-8')
    assert (tmp_path / LICENSES / 'GPL-2.0.txt').read_text(encoding='utf-8') == license_text


def test_every_bundled_project_has_a_notice():
    notice = text(f'ScoutSuite/output/data/{LICENSES}/NOTICE.txt')
    with zipfile.ZipFile(ROOT / 'ScoutSuite/output/data/includes.zip') as archive:
        folders = {name.partition('/')[0] for name in archive.namelist()}
    assert folders == set(BUNDLED)
    for part in (*BUNDLED.values(), 'Bootswatch',
                 'Copyright Fonticons, Inc.', 'Copyright 2012-2018 Thomas Park',
                 'Yehuda Katz', 'OpenJS Foundation', 'copyright NCC Group', 'The above copyright notice and this permission notice'):
        assert part in notice
    assert 'Creative Commons Attribution 4.0' in notice and 'no warranty' in notice
    fonts = text(f'ScoutSuite/output/data/{LICENSES}/OFL-1.1.txt')
    assert 'copyright Fonticons, Inc.' in fonts and fonts.endswith('OTHER DEALINGS IN THE FONT SOFTWARE.')


def test_copied_parts_are_named_with_their_license():
    notice = text('NOTICE.md')
    for source in ('Jason Ross', 'botocore', 'Opinel', 'Contributor Covenant'):
        assert source in notice
    container = text('docker/LICENSE')
    assert container.startswith('BSD 3-Clause License Copyright (c) 2020, Jason Ross')
    assert 'Redistributions of source code must retain the above copyright notice' in container
    assert 'Apache License Version 2.0' in text('licenses/Apache-2.0.txt')


def test_packages_contain_the_notices():
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))
    assert project['project']['license'] == 'GPL-2.0-only'
    assert project['project']['license-files'] == ['LICENSE', 'NOTICE.md', 'CHANGES.md', 'licenses/*.txt']
    assert '*.txt' in project['tool']['setuptools']['package-data']['*']
    manifest = (ROOT / 'MANIFEST.in').read_text(encoding='utf-8')
    for line in ('recursive-include docker Dockerfile* *.sh *.md LICENSE', 'recursive-include licenses *.txt'):
        assert line in manifest


def test_the_change_list_is_dated():
    changes = (ROOT / 'CHANGES.md').read_text(encoding='utf-8')
    dates = re.findall(r'^\| (2026-\d\d-\d\d)', changes, re.MULTILINE)
    assert dates and dates == sorted(dates) and dates[0] == '2026-10-30'
