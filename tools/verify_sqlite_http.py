"""Verify the SQLite report server over TCP on isolated loopback."""
import contextlib
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import json
from pathlib import Path
import pickle
import sqlite3
import sys
import tempfile
from urllib.parse import urlencode

sys.path.append(str(Path(__file__).resolve().parents[1]))

from piarun.report.http_data import MAX_RESPONSE_BYTES  # noqa: E402
from tools.report_server import running  # noqa: E402


INSTANCES = 'services¤ec2¤instances'


def _report(root):
    results = root / 'scoutsuite-results'
    assets = root / 'inc-piarun'
    results.mkdir()
    assets.mkdir()
    (root / 'report.html').write_bytes(b'<html>offline</html>')
    (assets / 'sample.js').write_bytes(b'/* offline */')
    (results / 'report-exceptions.js').write_bytes(b'exceptions = {}')
    instances = {f'r{i:05}': {'name': f'resource-{i:05}', 'active': i % 2 == 0, 'count': i,
                             'notes': None if i == 0 else 'synthetic', 'details': {'owner': 'team', 'region': 'test'},
                             'events': [1, False, None]} for i in range(2400)}
    services = {'ec2': {
        'instances_count': len(instances), 'findings': {}, 'instances': instances,
        'scalars': [0, False, None, 'hello', {'a': 1}, [1, 2]],
        'large': {'container': {f'k{i:06}': i for i in range(25000)}, 'value': 0},
        'oversized': {'payload': 'X' * (MAX_RESPONSE_BYTES + 1)},
    }}
    database = results / 'scoutsuite_results_report.db'
    with contextlib.closing(sqlite3.connect(database)) as connection, connection:
        connection.execute('CREATE TABLE unnamed (key TEXT PRIMARY KEY, value BLOB)')
        connection.executemany('INSERT INTO unnamed VALUES (?, ?)', (
            ('account_id', json.dumps('synthetic')), ('services', pickle.dumps(services, protocol=4))))
    return database


class Client:
    def __init__(self, port):
        self.port = port

    def request(self, route, query=None, expected=200, **options):
        target = '/api/' + route
        if query:
            target += '?' + urlencode(query)
        with contextlib.closing(HTTPConnection('127.0.0.1', self.port, timeout=15)) as connection:
            connection.request(options.get('method', 'GET'), target, headers=options.get('headers', {}))
            response = connection.getresponse()
            body = response.read(MAX_RESPONSE_BYTES + 1)
            assert response.status == expected, (route, response.status, expected)
            assert len(body) <= MAX_RESPONSE_BYTES
            assert response.getheader('Cache-Control') == 'no-store'
            assert response.getheader('X-Content-Type-Options') == 'nosniff'
            return body

    def data(self, route, **query):
        return json.loads(self.request(route, query))['data']

    def page(self, key, page, pagesize):
        return self.data('page', key=key, page=page, pagesize=pagesize)


def _paging(client):
    assert client.data('summary')['services']['ec2']['instances_count'] == 2400
    first, second, end = [client.page(INSTANCES, index, 40) for index in (0, 1, 59)]
    assert len(first) == len(second) == len(end) == 40
    assert not set(first).intersection(second)
    assert list(first)[0] == 'r00000'
    assert list(end)[-1] == 'r02399'
    assert client.page(INSTANCES, 60, 40) == {}
    assert first['r00000']['type'] == 'dict'
    assert 'name' in first['r00000']['keys']
    full = client.data('full', key=INSTANCES + '¤r00000')
    assert full['active'] is True
    assert full['count'] == 0 and full['notes'] is None
    assert full['events'] == [1, False, None]
    assert client.page('services¤ec2¤scalars', 0, 6) == [
        0, False, None, 'hello', {'type': 'dict', 'keys': ['a']}, {'type': 'list', 'length': 2}]
    metadata = client.page('services¤ec2¤large', 0, 2)
    assert metadata['value'] == 0
    assert metadata['container']['type'] == 'dict'
    assert metadata['container']['truncated'] is True
    assert len(metadata['container']['keys']) == 100
    assert metadata['container']['length'] == 25000
    assert len(json.dumps(metadata)) < 4000


def _parts(client):
    """A value above the limit arrives in parts. One text above the limit is refused and not cut."""
    part = client.data('part', key='services¤ec2', start=0)
    assert part['kind'] == 'object' and part['large'] == 'oversized' and part['next'] == 6
    names = [name for name, _ in part['entries']]
    assert names == ['instances_count', 'findings', 'instances', 'scalars', 'large'] and len(part['entries'][2][1]) == 2400
    assert client.data('part', key='services¤ec2', start=6) == {'entries': [], 'next': None, 'kind': 'object'}
    client.request('part', {'key': 'services¤ec2¤oversized¤payload', 'start': 0}, expected=413)
    client.request('part', {'key': 'services¤ec2', 'start': 0}, expected=403, headers={'Sec-Fetch-Site': 'cross-site'})


def _boundaries(client):
    oversized = 'services¤ec2¤oversized'
    client.request('full', {'key': oversized}, expected=413)
    client.request('page', {'key': oversized, 'page': 0, 'pagesize': 1}, expected=413)
    assert client.data('data', key=oversized) == {'type': 'dict', 'keys': ['payload']}
    client.request('page', {'key': INSTANCES, 'page': '-1', 'pagesize': 10}, expected=400)
    client.request('summary', expected=403, headers={'Origin': 'https://example.invalid'})
    client.request('summary', expected=403, headers={'Host': 'invalid.example'})
    client.request('summary', expected=403, headers={'Host': f'127.0.0.1:{client.port + 1}'})
    client.request('summary', expected=403, headers={'Sec-Fetch-Site': 'cross-site'})
    client.request('summary', headers={'Origin': f'http://127.0.0.1:{client.port}'})
    client.request('summary', expected=405, method='POST')
    client.request('scoutsuite-results/scoutsuite_results_report.db', expected=404)
    client.request('unrelated.html', expected=404)
    assert client.request('report.html') == b'<html>offline</html>'
    assert client.request('report.html', method='HEAD') == b''
    assert client.request('inc-piarun/sample.js') == b'/* offline */'
    assert client.request('scoutsuite-results/report-exceptions.js') == b'exceptions = {}'


def run_http_checks():
    with tempfile.TemporaryDirectory(prefix='piarun-sqlite-http-') as folder:
        database = _report(Path(folder))
        original = database.read_bytes()
        with running(database) as server:
            client = Client(server.server_port)
            _paging(client)
            _parts(client)
            _boundaries(client)
            with ThreadPoolExecutor(max_workers=12) as browser:
                bodies = browser.map(client.request, ['inc-piarun/sample.js'] * 24)
                assert all(body == b'/* offline */' for body in bodies)
        assert database.read_bytes() == original
    print('SQLite HTTP loopback: 2400 resources, 25000 keys, 8 MiB limit, same-origin and read-only checks passed')


if __name__ == '__main__':
    run_http_checks()
