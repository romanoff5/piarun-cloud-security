"""The report server of the product for a browser check, on a port of this computer that is free."""
import contextlib
from socketserver import ThreadingMixIn
from threading import Thread
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server


class _Quiet(WSGIRequestHandler):
    def log_message(self, format, *args):
        pass


class _Threads(ThreadingMixIn, WSGIServer):
    """Like the product, it answers several requests at once. With one thread, a waiting connection of the browser stops the page."""

    daemon_threads = True
    request_queue_size = 128


@contextlib.contextmanager
def served(page):
    """The address of a report whose results are in a database, from the report server of the product."""
    import cherrypy
    from ScoutSuite.core.server import Server
    cherrypy.log.screen = False
    tree = cherrypy._cptree.Tree()
    tree.mount(Server(str(next((page.parent / 'scoutsuite-results').glob('*.db')))), '/api')
    with make_server('127.0.0.1', 0, tree, server_class=_Threads, handler_class=_Quiet) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f'http://127.0.0.1:{server.server_port}/api/{page.name}'
        finally:
            server.shutdown()
