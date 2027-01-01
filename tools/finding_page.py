"""Where the browser checks find things on the pages for findings. The pages are in piarun/report/viewer/js/finding_pages.js."""
PAGE = '#report-page .finding-page'
ITEM = f'{PAGE} .finding-checked-item'
DETAILS = f'{ITEM} summary:text-is("Resource details")'
SEARCH = f'{PAGE} .finding-toolbar input[type=search]'
STATUS, SEVERITY = (f'{PAGE} .finding-toolbar label:has-text("{name}") select' for name in ('Finding status', 'Severity'))
COUNT = f'{PAGE} .findings-shown'
SAVED_STATUS = PAGE + ':has(h2:text-is("{}")) > dl > dt:text-is("Status") + dd'  # Of the two analyses of IAM.


def link(rule):
    """The name of a finding in the list of its service."""
    return f'{PAGE} .finding-list a[href$=".{rule}.items"]'


def finding_row(rule):
    return f'{PAGE} .finding-list tr:has(a[href$=".{rule}.items"])'


def open_finding(page, url, service, rule):
    """Opens a finding, and gives its first item with the details of the resource open and drawn."""
    page.goto(f'{url}#services.{service}.findings.{rule}.items')
    item = page.locator(ITEM).first
    item.wait_for(timeout=8000)
    item.locator('summary:text-is("Resource details")').click()
    item.locator('.resource-section .resource-section').first.wait_for(state='attached', timeout=8000)
    return item
