"""What the pages for findings must have in common with the former ones, for tools/verify_old_pages.py.

Their text is meant to be different (ticket 43). So this compares what a reader works with: which findings a list has and with which
counts, and the files of a finding. The new files have more: the path of each item, its places, and items without a resource.
"""
import csv
import io
import json
import re

FINDING_PAGE = re.compile(r'services\.[^.]+\.findings(?:\.(?P<rule>.+)\.items)?')
COUNTS = "address => Object.values(runResults.services[address.split('.')[1]].findings).map(" \
         'found => [found.description, found.flagged_items, found.checked_items])'
ROWS = "() => [...document.querySelectorAll('.finding-list tbody tr')].map(row => [...row.cells].map(cell => cell.innerText.trim()))"


def _list_problems(address, before, page):
    rows = [(row[0], row[3], row[4]) for row in page.evaluate(ROWS)]
    wanted = [(re.sub(r'\s+', ' ', str(title)).strip(), str(flagged), str(checked)) for title, flagged, checked in page.evaluate(COUNTS, address)]
    found = [(re.sub(r'\s+', ' ', title), flagged, checked) for title, flagged, checked in rows]
    if sorted(found) != sorted(wanted):
        yield f'the list has {sorted(set(wanted) ^ set(found))[:4]} only in one of the two'
    yield from (f'{title!r} was in the former list and is gone' for title, *_ in wanted if title in before['text'] and title not in
                {name for name, *_ in found})


def _former_rows(files):
    """The rows of the former JSON file. A flagged item without a resource had none, or null."""
    name, text = files.get('JSON', ('no file', ''))
    return name, [row for row in json.loads(text) if row is not None] if name != 'no file' else []


def _file_problems(before, now):
    former_name, former = _former_rows(before['files'])
    if not former:
        return
    name, text = now['files'].get('JSON', ('no file', '[]'))
    if name != former_name:
        yield f'the file is {name} and not {former_name}'
        return
    rows, new = json.loads(text), iter(json.loads(text))
    # In the same order, and each with all fields and values of the former row.
    lost = [row for row in former if not any(_has(other, row) for other in new)]
    if lost:
        yield f'{len(lost)} of {len(former)} rows are gone, first {str(lost[0])[:300]}'
    table = list(csv.reader(io.StringIO(now['files']['CSV'][1])))
    if len(table) - 1 != len(rows):
        yield f'{len(table) - 1} rows as CSV and {len(rows)} as JSON'


def _has(other, row):
    return all(name in other and other[name] == value for name, value in row.items()) if isinstance(row, dict) else row in other.values()


def finding_problems(former, new, where, read):
    """former, new: the tabs with both reports. where: addresses of findings. read: the script that gives the text and the files."""
    stored = former.url.startswith('http')  # From the report server, the former page is not asked for files.
    for address in where:
        before, now = former.evaluate(read, [address, not stored]), new.evaluate(read, [address, True])
        if FINDING_PAGE.fullmatch(address)['rule'] is None:
            problems = _list_problems(address, before, new)
        else:
            problems = () if stored else _file_problems(before, now)
        yield from (f'{address}: {problem}' for problem in problems)
