"""A synthetic report with the frame of piarun and small pages in place of the old ones, for tools/verify_report_frame.py."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
from threading import Thread

from piarun.report.page import RESOURCE_TYPES, TARGET, OldPages, write_page
from piarun.report.scan_files import FOLDER, Format, ScanFiles

ROOT = Path(__file__).resolve().parents[1]
PAGES = 'fake_pages.js'
HOSTILE = '<img src=x onerror="hacked=1">\'"{{x}}${1}</script><script>hacked=1</script>'
LBS = '#services.elbv2.regions.id.vpcs.id.lbs'


def sample():
    """The results of the appearance gate, with every kind of page that the small pages know."""
    results = json.loads((ROOT / 'tests/appearance/results.json').read_text(encoding='utf-8'))
    types = results['metadata']['compute']['elbv2']['resources']
    types['listeners'] = {'path': 'services.elbv2.listeners', 'count': 3}
    types['regions'] = {'path': 'services.elbv2.regions', 'count': 1}
    results['services']['elbv2']['filters'] = {'internal': {'description': 'Internal load balancers', 'items': []}}
    return results


def hostile():
    """Results with markup, and with a formula, in each text that the frame shows."""
    results = sample()
    results.update(provider_name=HOSTILE, account_id=HOSTILE, service_list=[HOSTILE])
    results['last_run'].update(version=HOSTILE, ruleset_name=HOSTILE, ruleset_about=HOSTILE, time=HOSTILE)
    results['last_run']['summary'][HOSTILE] = {**results['last_run']['summary']['eks'], 'status': HOSTILE}
    results['metadata'][HOSTILE] = {HOSTILE: {'resources': {HOSTILE: {'path': f'services.{HOSTILE}.x', 'count': 2}}}}
    finding = {'description': '=HYPERLINK("x")', 'flagged_items': 1, 'level': HOSTILE}
    results['services'][HOSTILE] = {'findings': {'rule': finding}}
    for row in results['collection_status']['coverage_matrix']['rows']:
        row.update(service=HOSTILE, region=HOSTILE, status=HOSTILE, denied_actions=[HOSTILE], collector_gaps=[HOSTILE])
    return results


def write_sample(folder, name, results, stored=Format.JAVASCRIPT):
    """Write the page with its data. results: None for a report whose data file is damaged."""
    files = ScanFiles(Path(folder), name, stored)
    (files.folder / FOLDER).mkdir(parents=True, exist_ok=True)
    text = 'scoutsuite_results =\n' + (json.dumps(results) if results else '{"services":')
    files.results.write_text(text, encoding='utf-8')
    files.exceptions.write_text('exceptions =\n{"ec2": {"rule": ["a"]}}', encoding='utf-8')
    shutil.copy(ROOT / 'tests/contract/viewer' / PAGES, files.folder / PAGES)
    page = write_page(files, OldPages(scripts=(PAGES,)))
    # Every AWS type has a page of its own. Without declarations the small pages are asked, as for Azure and Google Cloud.
    (files.folder / TARGET / RESOURCE_TYPES).write_text('globalThis.Piarun ??= {}\nPiarun.resourceTypes = {}\n', encoding='utf-8')
    return page


class _Reports(SimpleHTTPRequestHandler):
    """The folder of the reports, and the address of the report server for the results."""

    def __init__(self, *arguments, results, **options):
        self.results = results
        super().__init__(*arguments, **options)

    def do_GET(self):
        if self.path != '/summary':
            return super().do_GET()
        body = json.dumps({'data': self.results}).encode()
        self.send_response(200 if self.results else 503)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        return self.wfile.write(body)

    def log_message(self, *_):
        """The requests are of no interest."""


def serve(folder, results):
    """A server on this computer only. Close it with shutdown and server_close."""
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(_Reports, directory=str(folder), results=results))
    Thread(target=server.serve_forever, daemon=True).start()
    return server, f'http://127.0.0.1:{server.server_port}'
