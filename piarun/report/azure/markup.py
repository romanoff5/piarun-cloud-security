"""Text from a tenant as HTML. Everything is escaped here, and nothing else in this package writes an unescaped value."""
from __future__ import annotations

from collections.abc import Iterable, Sequence
import html
import json
from typing import Any
from urllib.parse import urlsplit

from piarun.contracts.json_text import thaw


class Markup(str):
    """HTML that this package has made. Any other text is a value and gets escaped."""


def text(value: object) -> Markup:
    """Characters that nobody sees, or that turn the direction of the text, are shown by their code."""
    if isinstance(value, Markup):
        return value
    shown = ''.join(one if one.isprintable() or one in '\n\t' else f'[U+{ord(one):04X}]' for one in str(value))
    return Markup(html.escape(shown, quote=True))


def element(name: str, *inside: object, **attributes: object) -> Markup:
    """class_ stands for the attribute class, and aria_label for aria-label."""
    given = ''.join(f' {key.rstrip("_").replace("_", "-")}="{text(value)}"'
                    for key, value in attributes.items() if value is not None)
    return Markup(f'<{name}{given}>{"".join(map(text, inside))}</{name}>')


def together(parts: Iterable[object]) -> Markup:
    return Markup(''.join(map(text, parts)))


def table(names: Sequence[str], rows: Iterable[Sequence[object]]) -> Markup:
    head = element('tr', *(element('th', name, scope='col') for name in names))
    body = together(element('tr', *(element('td', cell) for cell in row)) for row in rows)
    return element('div', element('table', element('thead', head), element('tbody', body)), class_='scroll')


def values(value: Any) -> Markup:
    """Observed values as JSON, complete and with sorted names."""
    return element('pre', json.dumps(thaw(value), ensure_ascii=False, sort_keys=True, indent=1))


def mark(word: str, kind: str = 'quiet') -> Markup:
    return element('span', word, class_=f'mark {kind}')


def link(address: str) -> Markup:
    """A link only to a plain https address. The page itself never opens it."""
    try:
        parts = urlsplit(address)
        safe = parts.scheme == 'https' and bool(parts.hostname) and '@' not in parts.netloc and address.isprintable()
    except ValueError:
        safe = False
    return element('a', address, href=address, rel='noreferrer noopener') if safe else element('code', address)
