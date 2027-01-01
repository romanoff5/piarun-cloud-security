"""Local report server selection for the legacy scan entry point."""
import os


def serve(database, host, port):
    if os.environ.get('PIARUN_LEGACY_REPORT_SERVER') == '1':
        from ScoutSuite.core.server import Server
        Server.init(database, host, port)
        return
    from piarun.report.http_server import serve as serve_report
    serve_report(database, host, port)
