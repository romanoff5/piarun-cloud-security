"""Capture deterministic screenshots of the HTML report from synthetic data.

    python -B tools/capture_report_screens.py OUTPUT_DIR [--theme dark|light] [--widths 1440,768,390]
                                              [--views dashboard,findings] [--report REPORT.html]

Uses the same synthetic report, installed browser and file-only request guard as
tools/verify_report_e2e.py. Animations and the caret are off, so two runs on one
machine can be compared. It is a review aid, not a pass/fail gate, and it never
reads real scan results unless --report names a file.
"""
import argparse
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.verify_report_e2e import _launch, build_report  # noqa: E402

EXPAND = '#list-secretsmanager-secret-policy-public button.finding'
# name -> (URL fragment, selector to wait for, selectors to click in order)
VIEWS = {
    'dashboard': ('', '#last_run .service-status', ()),
    'findings': ('#services.secretsmanager.findings', '#list-secretsmanager-secret-policy-public', ()),
    'finding-details': ('#services.secretsmanager.findings', EXPAND, (EXPAND,)),
    'resource': ('#services.elbv2.findings.elbv2-internet-facing-alb-without-waf.items', 'text=Origin exposure:', ()),
    'history': ('', '#scout-history-toggle', ('#scout-history-toggle',)),
    'settings-menu': ('', 'a.dropdown-toggle:has(i.fa-cog)', ('a.dropdown-toggle:has(i.fa-cog)',)),
    'dialog': ('', 'a.dropdown-toggle:has(i.fa-cog)',
               ('a.dropdown-toggle:has(i.fa-cog)', 'a.dropdown-item:has-text("Execution Details")')),
}


def capture(report, output, theme, widths, views, profile):
    from playwright.sync_api import sync_playwright

    output.mkdir(parents=True, exist_ok=True)
    url = report.resolve().as_uri()
    failures = []
    with sync_playwright() as playwright:
        context = _launch(playwright, profile)
        context.route('**/*', lambda route: route.continue_() if route.request.url.startswith('file:') else route.abort())
        context.add_init_script("localStorage.setItem('dark_theme_enabled', '%s')" % str(theme == 'dark').lower())
        for width in widths:
            for name in views:
                fragment, ready, clicks = VIEWS[name]
                page = context.new_page()
                page.set_viewport_size({'width': width, 'height': 900})
                page.emulate_media(reduced_motion='reduce')
                target = output / ('%s-%s-%d.png' % (name, theme, width))
                try:
                    page.goto(url + fragment)
                    page.locator(ready).first.wait_for(state='attached', timeout=8000)
                    page.wait_for_selector('#please-wait-modal', state='hidden', timeout=8000)
                    for selector in clicks:
                        page.locator(selector).first.click(timeout=4000)
                    page.wait_for_timeout(350)
                    page.screenshot(path=str(target), animations='disabled', caret='hide')
                    overflow = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
                    print('%s%s' % (target.name, '  PAGE OVERFLOW %dpx' % overflow if overflow > 0 else ''), flush=True)
                except Exception as error:  # A view that a layout cannot reach is reported, not hidden.
                    failures.append('%s: %s' % (target.name, str(error).splitlines()[0]))
                page.close()
        context.close()
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('output', type=Path)
    parser.add_argument('--theme', choices=('dark', 'light'), default='dark')
    parser.add_argument('--widths', default='1440')
    parser.add_argument('--views', default=','.join(VIEWS))
    parser.add_argument('--report', type=Path)
    parser.add_argument('--build-only', action='store_true', help='write the synthetic report to OUTPUT_DIR')
    args = parser.parse_args()
    if args.build_only:
        print(build_report(args.output))
        return
    with tempfile.TemporaryDirectory(prefix='scoutsuite-screens-', ignore_cleanup_errors=True) as directory:
        report = args.report or build_report(Path(directory) / 'report')
        failures = capture(report, args.output, args.theme, [int(w) for w in args.widths.split(',')],
                           args.views.split(','), Path(directory) / 'browser')
    for failure in failures:
        print('NOT CAPTURED ' + failure, flush=True)
    raise SystemExit(1 if failures else 0)


if __name__ == '__main__':
    main()
