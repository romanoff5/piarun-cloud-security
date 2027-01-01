"""The report server of the product for a browser check, on a port of this computer that is free."""
import contextlib
from threading import Thread
from wsgiref.simple_server import WSGIRequestHandler, make_server


class _Quiet(WSGIRequestHandler):
    def log_message(self, format, *args):
        pass


@contextlib.contextmanager
def served(page):
    """The address of a report whose results are in a database, from the report server of the product."""
    import cherrypy
    from ScoutSuite.core.server import Server
    cherrypy.log.screen = False
    tree = cherrypy._cptree.Tree()
    tree.mount(Server(str(next((page.parent / 'scoutsuite-results').glob('*.db')))), '/api')
    with make_server('127.0.0.1', 0, tree, handler_class=_Quiet) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f'http://127.0.0.1:{server.server_port}/api/{page.name}'
        finally:
            server.shutdown()
