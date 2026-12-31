"""The one browser and the one set of fonts that the reference images of the report are made with.

The browser is the build that the pinned Playwright release was made for. The fonts are those of the Ubuntu 24.04 package
fonts-liberation; no other font of the computer is visible to the browser. Both are fixed by SHA-256.
"""
import hashlib
import os
from pathlib import Path
import platform
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.ci_downloads import fetch, unpack  # noqa: E402

PLAYWRIGHT = '1.64.1'  # tests/requirements-offline.txt. A newer release brings another browser, and so new images.
BROWSER_VERSION = '156.0.8078.4'
BROWSER_URL = f'https://cdn.playwright.dev/builds/cft/{BROWSER_VERSION}/linux64/chrome-headless-shell-linux64.zip'
BROWSER_SHA256 = 'c3e50596aef52c58f8fda3c6b3411c33d34c88b177b3ed1c2243359fd3b8ba20'
PROGRAM = 'chrome-headless-shell-linux64/chrome-headless-shell'
FONT_SOURCE = Path('/usr/share/fonts/truetype/liberation')
FONTS = {
    'LiberationSans-Regular.ttf': '4659bc0c58c5028dd488ec928d41d9265db43d9b669fc14ca8b0832daca7b144',
    'LiberationSans-Bold.ttf': '3973aa5054fb467dd5627245d3dc82e37bf16fe075756156a570455871351582',
    'LiberationSans-Italic.ttf': '830c5fa600505fb4c1a271b4271c53c44bae43f492b2a240d0e98a3a7a380121',
    'LiberationSans-BoldItalic.ttf': 'c80fa7f2ffa0e01d4d8dcd6a6d1e43eda665222d1b4db597dde1174c456006cf',
    'LiberationMono-Regular.ttf': '395fa5ab8d40c8eba390ced528744ea75a7f69aabf3e68b6f925ca0e39a27370',
    'LiberationMono-Bold.ttf': '626655e94dd82f3f42549daf995c921b0915fa8ab1f4b839559e8892ea41d240',
}
# The report asks for Inter, Segoe UI, Arial and for Consolas, ui-monospace. Liberation has the measures of Arial.
FONTCONFIG = '''<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <dir>{fonts}</dir>
  <cachedir>{cache}</cachedir>
  <alias binding="same"><family>Arial</family><prefer><family>Liberation Sans</family></prefer></alias>
  <alias binding="same"><family>sans-serif</family><prefer><family>Liberation Sans</family></prefer></alias>
  <alias binding="same"><family>monospace</family><prefer><family>Liberation Mono</family></prefer></alias>
</fontconfig>
'''
# Drawing by the processor only, without the settings of the screen or the system.
# Without --disable-partial-raster the arrow of a select changes with the number of pictures taken before.
ARGUMENTS = ('--disable-gpu', '--force-color-profile=srgb', '--font-render-hinting=none', '--disable-lcd-text',
             '--disable-partial-raster', '--hide-scrollbars')


def acquire(folder):
    """Download the fixed browser into a folder. Part of the online setup of the CI."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    archive = fetch(BROWSER_URL, BROWSER_SHA256, folder / 'browser.zip')
    unpack(archive, folder)
    archive.unlink()
    return program_in(folder)


def program_in(folder):
    """The fixed browser in a folder that acquire filled. Never another browser of the computer."""
    program = Path(folder) / PROGRAM
    if not program.is_file():
        raise RuntimeError(f'The fixed browser {BROWSER_VERSION} is missing: {program}. '
                           'Get it with: python tools/appearance/environment.py FOLDER')
    if (platform.system(), platform.machine()) != ('Linux', 'x86_64'):
        raise RuntimeError('The fixed browser runs on Linux x86-64 only, for example Ubuntu 24.04 in WSL')
    return program


def prepare_fonts(folder, source=FONT_SOURCE):
    """Copy the fixed fonts and write the settings that show only them. Return the path of the settings."""
    fonts = Path(folder) / 'fonts'
    fonts.mkdir(parents=True, exist_ok=True)
    for name, digest in FONTS.items():
        font = source / name
        if not font.is_file():
            raise RuntimeError(f'A font is missing: {font}. It is in the Ubuntu 24.04 package fonts-liberation')
        if hashlib.sha256(font.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f'{font} is not the version that the reference images were made with')
        shutil.copyfile(font, fonts / name)
    settings = Path(folder) / 'fonts.conf'
    settings.write_text(FONTCONFIG.format(fonts=fonts, cache=Path(folder) / 'font-cache'), encoding='utf-8')
    return settings


def launch(playwright, program, settings):
    """Start the fixed browser with the fixed fonts, and check that it is the expected version."""
    environment = {**os.environ, 'FONTCONFIG_FILE': str(settings), 'LANG': 'C.UTF-8', 'TZ': 'UTC'}
    browser = playwright.chromium.launch(executable_path=str(program), args=list(ARGUMENTS), env=environment)
    if browser.version != BROWSER_VERSION:
        browser.close()
        raise RuntimeError(f'The browser is {browser.version}, not {BROWSER_VERSION}')
    return browser


if __name__ == '__main__':
    print(acquire(sys.argv[1]))
