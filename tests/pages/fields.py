"""Which fields of a resource each page of today's report shows. It is the requirement for the new pages of ticket 42.

    python -B -m tests.pages.fields            # compare the pages of today with the record
    python -B -m tests.pages.fields --record   # write the record again, and name the reason in the commit

Every value of one resource is changed, one after the other, and the page is drawn again (fields.js). So a field counts as shown
if a reader can see that it changed, whatever its label or form is. Needs an installed browser, like the gates in tools/.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile

from tests.pages.reports import SCANS, first, paths


RECORD = Path(__file__).parents[1] / 'data/page-fields.json'
SCRIPT = Path(__file__).with_name('fields.js')
# shown: can be read. closed: in a part that a reader has to open. look: only colours or the form change. missing: no difference.
KINDS = ('shown', 'closed', 'look', 'missing')
BROWSERS = 4


def example(results, path):
    """Names of a resource of this type, or of the object itself if the page is about a single one. None: no content."""
    names = first(results, path.split('.'))
    if names is None:
        return None
    node = results
    for name in names:
        node = node[name]
    one = sorted(node)[0]
    return [*names, one] if isinstance(node[one], dict) else names


def by_kind(found):
    """{kind: paths of fields}, or the error."""
    if 'error' in found:
        return found
    return {kind: sorted(path for path, now in found.items() if now == kind) for kind in KINDS}


def observed(page, examples):
    """{type: fields by kind} of a report. page: its file."""
    from playwright.sync_api import sync_playwright
    from tools.verify_old_pages import opened
    from tools.verify_report_e2e import _launch
    with sync_playwright() as playwright, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        browser, problems = _launch(playwright, profile), []
        tab = opened(browser, page.as_uri(), problems)
        tab.evaluate(SCRIPT.read_text(encoding='utf-8') + 'null')  # Otherwise the browser calls the function at the end.
        found = {path: by_kind(tab.evaluate('fieldsOf', [path, names])) for path, names in examples.items()}
        browser.close()
    assert not problems, problems
    return found


def reports(folder):
    """The files of reports that together have every type."""
    from tools.appearance.data import write_report
    for name, scan in (*SCANS.items(), ('saved', write_report)):
        target = folder / name
        target.mkdir()
        scan(target)
        yield next(target.glob('*.html'))


def observe_all():
    from tools.verify_old_pages import results_of
    with tempfile.TemporaryDirectory(prefix='page-fields-', ignore_cleanup_errors=True) as folder:
        work, known = [], set()
        for page in reports(Path(folder)):
            results = results_of(page)
            examples = {path: names for path in paths() if path not in known and (names := example(results, path))}
            known |= examples.keys()
            # The types of a service are next to each other and can all be large, so every browser gets each fourth one.
            work += [(page, dict(part)) for start in range(BROWSERS) if (part := list(examples.items())[start::BROWSERS])]
        with ThreadPoolExecutor(BROWSERS) as executor:
            parts = list(executor.map(lambda job: observed(*job), work))
    return {path: fields for part in parts for path, fields in part.items()}


def recorded():
    return json.loads(RECORD.read_text(encoding='utf-8'))


def differences(old, new):
    """Where two records differ, as text."""
    for path in sorted({*old, *new}):
        before, after = old.get(path), new.get(path)
        if before != after:
            yield f'{path}:\n  record {json.dumps(before)[:600]}\n  now    {json.dumps(after)[:600]}'


def main(arguments):
    now = observe_all()
    if arguments == ['--record']:
        RECORD.write_text(json.dumps(now, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
        return 0
    found = list(differences(recorded(), now))
    print(*found, f'Fields of {len(now)} pages, {len(found)} differences', sep='\n')
    return int(bool(found))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
