"""The report server of the product for a browser check, on a port of this computer that is free."""
import contextlib
from pathlib import Path
from threading import Thread

from piarun.report.http_server import create_server


@contextlib.contextmanager
def running(database):
    """Run the product's report server on an ephemeral IPv4 loopback port."""
    with create_server(database, '127.0.0.1', 0) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield server
        finally:
            server.shutdown()
            worker.join(timeout=10)
            assert not worker.is_alive()


@contextlib.contextmanager
def served(page):
    """The address of the named report, for an offline browser check."""
    page = Path(page)
    database = page.parent / 'scoutsuite-results' / f'scoutsuite_results_{page.stem}.db'
    with running(database) as server:
        yield server.url
