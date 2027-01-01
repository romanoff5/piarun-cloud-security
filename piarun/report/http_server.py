"""Read-only HTTP access to a saved SQLite report on a loopback address."""
import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
import socket
from socketserver import TCPServer
from threading import BoundedSemaphore

from piarun.contracts.checks import SchemaError
from piarun.contracts.sqlite import open_results
from piarun.report.http_data import DATA_ROUTES, ResponseError, result_response
from piarun.report.http_files import ReportFiles
from piarun.report.kept_results import KeptResults


WORKERS = 5
REQUEST_TIMEOUT = 10
PREFIX = '/api/'


class _ReportHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Report identifiers and resource paths can occur in query strings.
        pass

    def _checked_host(self):
        hosts = self.headers.get_all('Host', [])
        if len(hosts) != 1 or hosts[0].lower() not in self.server.authorities:
            raise ResponseError(403, 'Invalid local report host')
        host = hosts[0].lower()
        origins = self.headers.get_all('Origin', [])
        if origins not in ([], [f'http://{host}']) or self.headers.get('Sec-Fetch-Site', '').lower() == 'cross-site':
            raise ResponseError(403, 'Cross-origin access denied')

    def _route(self):
        self._checked_host()
        path, _, query = self.path.partition('?')
        if not path.startswith(PREFIX):
            raise ResponseError(404)
        route = path[len(PREFIX):]
        files = self.server.files
        if route in DATA_ROUTES:
            return 'application/json; charset=utf-8', result_response(files.database, route, query, self.server.results)
        return files.response(route)

    def _respond(self, status, media_type, body):
        self.send_response(status)
        self.send_header('Content-Type', media_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Connection', 'close')
        if status == 405:
            self.send_header('Allow', 'GET, HEAD')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def send_error(self, code, message=None, explain=None):
        self.close_connection = True
        body = (HTTPStatus(code).phrase + '\n').encode('ascii')
        self._respond(code, 'text/plain; charset=utf-8', body)

    def do_GET(self):
        try:
            media_type, body = self._route()
        except ResponseError as error:
            body = (str(error) or HTTPStatus(error.status).phrase) + '\n'
            self._respond(error.status, 'text/plain; charset=utf-8', body.encode('utf-8'))
        except (SchemaError, UnicodeError):
            self.send_error(422)
        except OSError:
            self.send_error(404)
        else:
            self._respond(200, media_type, body)

    do_HEAD = do_GET

    def do_POST(self):
        self.send_error(405)

    do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_POST


class _ReportServer(ThreadingHTTPServer):
    daemon_threads = False
    allow_reuse_address = False
    allow_reuse_port = False
    request_queue_size = 128

    def __init__(self, address, port, files):
        self.address_family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
        self.files, self.results = files, KeptResults()
        self._workers = BoundedSemaphore(WORKERS)
        super().__init__((str(address), port), _ReportHandler)
        literal = f'[{address}]' if address.version == 6 else str(address)
        self.authorities = frozenset(self.authority(host) for host in (literal, 'localhost'))
        self.url = f'http://{self.authority(literal)}{PREFIX}{files.page_url}'

    def authority(self, host):
        return host if self.server_port == 80 else f'{host}:{self.server_port}'

    def server_bind(self):
        # HTTPServer normally resolves a host name even for a numeric address.
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(REQUEST_TIMEOUT)
        return connection, address

    def process_request(self, request, client_address):
        if not self._workers.acquire(timeout=REQUEST_TIMEOUT):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._workers.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._workers.release()

    def handle_error(self, request, client_address):
        # Never log a traceback containing the report path or user data.
        pass


def create_server(database, host, port):
    """Validate the report and bind an HTTP server to a numeric loopback address."""
    address = ip_address(host)
    if not address.is_loopback or getattr(address, 'scope_id', None):
        raise ValueError('Report API is restricted to numeric loopback interfaces')
    files = ReportFiles(database)
    with open_results(files.database):
        return _ReportServer(address, port, files)


def serve(database, host, port):
    """Serve until interrupted, then release the loopback socket."""
    with create_server(database, host, port) as server:
        print(server.url, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main(arguments=None):
    parser = argparse.ArgumentParser(description='Serve a saved SQLite report on loopback.')
    parser.add_argument('database', help='Path to scoutsuite_results_*.db')
    parser.add_argument('--host', default='127.0.0.1', help='Numeric loopback address')
    parser.add_argument('--port', type=int, default=8000, help='HTTP port (0 selects a free port)')
    options = parser.parse_args(arguments)
    try:
        serve(options.database, options.host, options.port)
    except (OSError, ValueError, OverflowError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
