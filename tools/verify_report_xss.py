"""Isolated adversarial JS/Chromium checks (outside guarded pytest, still offline).

The main M01 pytest suite deliberately blocks all subprocess creation. This
entry point is executed by the separate CI gate under OS network isolation
(with cloud credentials removed), so Node and headless Chromium can run.
"""
from pathlib import Path
import os
import runpy
import shutil
import subprocess
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def check_report_templates():
    """Compile every provider template and show every rule text with the Handlebars build shipped in reports."""
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Node is required to compile the report templates')
    data = ROOT / 'ScoutSuite' / 'output' / 'data'
    with tempfile.TemporaryDirectory(prefix='scoutsuite-templates-') as directory:
        with zipfile.ZipFile(data / 'includes.zip') as archive:
            library = archive.extract('inc-handlebars/handlebars.min.js', directory)
        subprocess.run([node, str(ROOT / 'tools' / 'verify_report_templates.js'), library, str(data)],
                       check=True, timeout=120)
        subprocess.run([node, str(ROOT / 'tools' / 'verify_rule_texts.js'), library,
                        str(data / 'inc-scoutsuite' / 'rule_text.js'), str(ROOT / 'ScoutSuite' / 'providers'),
                        str(ROOT / 'piarun' / 'providers')],
                       check=True, timeout=120)


def main():
    check_report_templates()
    tests = runpy.run_path(str(ROOT / 'tests' / 'test_m09b_xss_audit.py'))
    tests['check_legacy_js_action_parser_rejects_code_injection_and_malicious_urls']()
    print('XSS action parser adversarial checks: PASSED', flush=True)
    tests['check_dashboard_color_never_renders_incomplete_evidence_as_good']()
    print('Incomplete-evidence status rendering checks: PASSED', flush=True)
    tests['check_sqlite_regional_fields_dispatch_by_data_shape']()
    print('SQLite regional scalar/collection dispatch checks: PASSED', flush=True)
    with tempfile.TemporaryDirectory(prefix='scoutsuite-xss-browser-') as directory:
        ran = tests['check_compiled_markup_blocks_dom_xss_in_real_chromium_when_available'](
            Path(directory))
        if not ran and os.name != 'nt':
            raise RuntimeError('Headless Chromium/Chrome is required for the Linux XSS security gate')
        print('Headless browser DOM XSS checks: ' + ('PASSED' if ran else 'NOT AVAILABLE (Windows)'),
              flush=True)


if __name__ == '__main__':
    main()
