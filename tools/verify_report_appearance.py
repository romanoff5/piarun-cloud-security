"""Compare the look of the HTML report with the approved reference images; see docs/design/REFERENCE_IMAGES.md.

    python -B tools/verify_report_appearance.py --browser FOLDER [--output FOLDER]
    python -B tools/verify_report_appearance.py --browser FOLDER --update

FOLDER has the fixed browser of tools/appearance/environment.py. Each view is compared in both themes and three widths. The gate
fails for a difference, a missing or superfluous image, a view that cannot be opened and a missing browser. The output folder
then has the new images in "new" and a comparison in "differences". --update replaces the reference images that differ.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import tempfile
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.appearance import planted  # noqa: E402
from tools.appearance.compare import difference, smaller  # noqa: E402
from tools.appearance.data import write_report  # noqa: E402
from tools.appearance.environment import launch, prepare_fonts, program_in  # noqa: E402
from tools.appearance.views import (  # noqa: E402
    THEMES, VIEWS, WIDTHS, expected_images, image_name, open_view, photograph, set_theme)

IMAGES = ROOT / 'tests/appearance/images'
WORKERS = 3


class Problem(NamedTuple):
    place: str
    text: str
    image: bytes = b''  # The new image.
    sheet: bytes = b''

    def __str__(self):
        return f'{self.place}: {self.text}'


def place(view, theme, width):
    return f'view {view}, {theme} theme, {width} px'


def superfluous(names, expected):
    """Images that no view uses. They would look like coverage."""
    return [Problem(f'image {name}', 'no view uses it; delete it') for name in sorted(set(names) - set(expected))]


def judge(where, reference, now, compare):
    """The problem of one view, or None. reference: None if there is no reference image."""
    if reference is None:
        return Problem(where, 'there is no reference image', now)
    found = compare(reference, now)
    return Problem(where, found.text, now, found.sheet) if found else None


def _context(browser, theme):
    context = browser.new_context(locale='en-US', timezone_id='UTC', device_scale_factor=1)
    context.route('**/*', lambda route: route.continue_() if route.request.url.startswith('file:') else route.abort())
    set_theme(context, theme)
    return context


def _check_group(program, settings, report, theme, width):
    """All views in one theme and width, in a browser of their own. Returns {image name: problem}."""
    from playwright.sync_api import sync_playwright
    problems = {}
    with sync_playwright() as playwright:
        browser = launch(playwright, program, settings)
        context, tool = _context(browser, theme), browser.new_page()
        for name, view in VIEWS.items():
            page, where, image = context.new_page(), place(name, theme, width), image_name(name, theme, width)
            path = IMAGES / image
            try:
                open_view(page, report, view, width)
                now = photograph(page, view)
                reference = path.read_bytes() if path.is_file() else None
                problem = judge(where, reference, now, lambda *images: difference(tool, *images))
                problems[image] = problem and problem._replace(image=smaller(tool, now))
            except Exception as error:  # A view that cannot be opened is a failure of the gate, not of the other views.
                problems[image] = Problem(where, 'not compared: ' + str(error).splitlines()[0])
            page.close()
        browser.close()
    return {image: problem for image, problem in problems.items() if problem}


def check(folder):
    """Compare every view, then plant changes to prove that the comparison finds them. folder: the fixed browser."""
    program = program_in(folder)
    with tempfile.TemporaryDirectory(prefix='report-appearance-', ignore_cleanup_errors=True) as work:
        settings, report = prepare_fonts(work), write_report(Path(work) / 'report')
        groups = [(program, settings, report, theme, width) for width in WIDTHS for theme in THEMES]
        with ThreadPoolExecutor(WORKERS) as executor:
            planned = [executor.submit(_check_group, *group) for group in groups]
            proof = executor.submit(planted.problems, program, settings, report, _context)
            problems = {image: problem for group in planned for image, problem in group.result().items()}
        return problems, proof.result()


def write_output(folder, problems):
    """Write the new images and the comparisons. Those of an earlier run go, because they would mislead."""
    for kind, content in (('new', 'image'), ('differences', 'sheet')):
        (folder / kind).mkdir(parents=True, exist_ok=True)
        for image in expected_images():
            (folder / kind / image).unlink(missing_ok=True)
        for image, problem in problems.items():
            if getattr(problem, content):
                (folder / kind / image).write_bytes(getattr(problem, content))


def update(problems):
    """Replace the reference images that differ and delete the superfluous ones. Returns what could not be replaced."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    for image, problem in problems.items():
        if problem.image:
            (IMAGES / image).write_bytes(problem.image)
            print(f'replaced {image}: {problem.text}', flush=True)
    for name in {path.name for path in IMAGES.iterdir()} - expected_images():
        (IMAGES / name).unlink()
        print(f'deleted {name}', flush=True)
    return [problem for problem in problems.values() if not problem.image]


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--browser', type=Path, required=True, help='folder with the fixed browser')
    parser.add_argument('--output', type=Path, help='folder for new images and comparisons if the gate fails')
    parser.add_argument('--update', action='store_true', help='replace the reference images that differ')
    options = parser.parse_args(arguments)
    differences, unproved = check(options.browser)
    if options.output:
        write_output(options.output, differences)
    problems = update(differences) if options.update else [
        *differences.values(), *superfluous((path.name for path in IMAGES.glob('*')), expected_images())]
    for problem in [*problems, *unproved]:
        print(f'APPEARANCE FAILED: {problem}', flush=True)
    if problems or unproved:
        print('Approve a wanted change as in docs/design/REFERENCE_IMAGES.md', flush=True)
        return 1
    print(f'Appearance of the report: {len(expected_images())} images of {len(VIEWS)} views, PASSED', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
