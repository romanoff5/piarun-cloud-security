"""M09-B offline asset and local report API hardening regression tests."""
import io
from html.parser import HTMLParser
import stat
import zipfile
from pathlib import Path

import pytest

from ScoutSuite.output.html import safe_extract_report_assets
from ScoutSuite.core.server import Server, MAX_PAGE_SIZE


def archive_with(name, payload=b'ok', symlink=False):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        info = zipfile.ZipInfo(name)
        # ZipInfo normalizes Windows separators in its constructor. Restore the
        # raw archive name to exercise malformed ZIP entries on both platforms.
        info.filename = name
        if symlink:
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
        z.writestr(info, payload)
    # Windows zipfile normalizes separators again when writing headers.
    # Patch both local/central directory filename bytes (same byte length)
    # so the opened archive contains the intended hostile raw backslash.
    raw = stream.getvalue()
    if chr(92) in name:
        normalized = name.replace(chr(92), '/').encode('ascii')
        hostile = name.encode('ascii')
        raw = raw.replace(normalized, hostile)
    return zipfile.ZipFile(io.BytesIO(raw))


def test_bundled_third_party_assets_extract_offline(tmp_path):
    root = Path(__file__).resolve().parents[1]
    archive = root / 'ScoutSuite/output/data/includes.zip'
    with zipfile.ZipFile(archive) as z:
        safe_extract_report_assets(z, tmp_path)
    assert (tmp_path / 'inc-fontawesome/css/all.min.css').is_file()
    assert (tmp_path / 'inc-jquery/jquery.min.js').is_file()


def test_bundled_assets_match_the_pinned_manifest():
    from tools.build_report_assets import read_manifest, verify
    manifest = read_manifest()
    assert verify(manifest) == []
    report = (Path(__file__).resolve().parents[1] / 'ScoutSuite/output/data/html/report.html').read_text(encoding='utf-8')
    for name in ('inc-jquery/jquery.min.js', 'inc-handlebars/handlebars.min.js', 'inc-bootstrap/js/bootstrap.min.js'):
        assert 'src="' + name + '"' in report
        assert manifest['files'][name]['package'] in manifest['packages']


def test_asset_verification_reports_changed_missing_and_extra_files(tmp_path):
    from tools.build_report_assets import verify
    archive = tmp_path / 'assets.zip'
    with zipfile.ZipFile(archive, 'w') as bundle:
        bundle.writestr('changed.js', 'tampered')
        bundle.writestr('extra.js', 'x')
    manifest = {'files': {'changed.js': {'sha256': '0' * 64}, 'absent.js': {'sha256': '0' * 64}}}
    assert verify(manifest, archive) == ['missing: absent.js', 'not in manifest: extra.js', 'digest mismatch: changed.js']


def test_asset_build_rejects_a_tarball_with_the_wrong_integrity(tmp_path):
    from tools.build_report_assets import ARCHIVE, build, read_manifest
    manifest = read_manifest()
    for name, package in manifest['packages'].items():
        (tmp_path / '{}-{}.tgz'.format(name, package['version'])).write_bytes(b'not the published package')
    before = ARCHIVE.read_bytes()
    with pytest.raises(ValueError, match='Integrity mismatch'):
        build(manifest, tmp_path)
    assert ARCHIVE.read_bytes() == before


def test_approved_local_assets_extract(tmp_path):
    with archive_with('inc-fontawesome/css/all.min.css') as z:
        safe_extract_report_assets(z, tmp_path)
    assert (tmp_path / 'inc-fontawesome/css/all.min.css').read_bytes() == b'ok'


@pytest.mark.parametrize('path', [
    '../payload.txt', '/tmp/escape', 'inc-fontawesome/../../escape',
    'inc-fontawesome/../evil.txt', 'other-dir/file.txt',
    'inc-fontawesome\\css\\evil.txt', 'inc-fontawesome//double.txt',
])
def test_zip_traversal_and_unapproved_paths_are_rejected(tmp_path, path):
    with archive_with(path) as z:
        with pytest.raises(ValueError):
            safe_extract_report_assets(z, tmp_path)
    assert not list(tmp_path.iterdir())


def test_zip_symlink_and_existing_symlink_destinations_are_rejected(tmp_path):
    with archive_with('inc-jquery/evil', symlink=True) as z:
        with pytest.raises(ValueError):
            safe_extract_report_assets(z, tmp_path)
    outside = tmp_path.parent / 'outside-test'
    outside.mkdir(exist_ok=True)
    (tmp_path / 'inc-jquery').symlink_to(outside, target_is_directory=True)
    with archive_with('inc-jquery/file.js') as z:
        with pytest.raises(ValueError):
            safe_extract_report_assets(z, tmp_path)
    assert not (outside / 'file.js').exists()


@pytest.mark.parametrize('key', [
    'a¤..¤b', 'foo¤__class__', 'services¤constructor',
    'a¤prototype', 'a¤¤b', 'x' * 2049,
])
def test_api_rejects_malformed_or_prototype_paths(key):
    import cherrypy
    with pytest.raises(cherrypy.HTTPError) as error:
        Server.get_item({'a': {'b': 1}}, key)
    assert error.value.status == 400


def test_api_preserves_literal_aws_identifiers_containing_path_separators():
    resources = {'roles': {'team/devops': {'name': 'safe'},
                           '../secret': {'name': 'literal'},
                           'windows\\\\path': {'name': 'legacy'}}}
    assert Server.get_item(resources, 'roles¤team/devops¤name') == 'safe'
    assert Server.get_item(resources, 'roles¤../secret¤name') == 'literal'
    assert Server.get_item(resources, 'roles¤windows\\\\path¤name') == 'legacy'


def test_api_rejects_missing_keys_and_invalid_array_indices():
    import cherrypy
    for key in ['missing', 'a¤9999']:
        with pytest.raises(cherrypy.HTTPError):
            Server.get_item({'a': [1]}, key)
    assert Server.get_item({'a': [1, 2]}, 'a¤1') == 2


@pytest.mark.parametrize('value', [
    '-1', '1e5', 'NaN', '3.0', '99999999999999999999999', 'abc', None,
])
def test_pagination_rejects_invalid_numbers(value):
    import cherrypy
    with pytest.raises(cherrypy.HTTPError):
        Server.parse_bounded_integer(value, MAX_PAGE_SIZE, minimum=1)
    assert Server.parse_bounded_integer('100', MAX_PAGE_SIZE, minimum=1) == 100


def test_report_has_no_remote_assets_or_unsafe_eval():
    root = Path(__file__).resolve().parents[1] / 'ScoutSuite/output/data'
    html = (root / 'html/report.html').read_text(encoding='utf-8')
    helper = (root / 'inc-scoutsuite/helpers.js').read_text(encoding='utf-8')
    script = (root / 'inc-scoutsuite/scoutsuite.js').read_text(encoding='utf-8')
    class RemoteResources(HTMLParser):
        def __init__(self):
            super().__init__()
            self.external = []

        def handle_starttag(self, tag, attrs):
            if tag in ('script', 'link'):
                self.external.extend(value for key, value in attrs
                                     if key in ('src', 'href') and value and
                                     value.startswith(('http://', 'https://')))

    parser = RemoteResources()
    parser.feed(html)
    assert parser.external == []
    assert 'eval(JSON.stringify(entities))' not in helper + script
    assert 'element.innerHTML = value' not in script
    assert "delete body['description']" not in helper
    assert "delete rule[attribute]" not in helper
