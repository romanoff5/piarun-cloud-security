"""Only files used by the report viewer are available through HTTP."""
from pathlib import Path
from urllib.parse import quote, unquote

from piarun.report.http_data import MAX_RESPONSE_BYTES, ResponseError


MEDIA_TYPES = {
    '.css': 'text/css', '.js': 'text/javascript', '.txt': 'text/plain', '.ico': 'image/x-icon',
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif',
    '.svg': 'image/svg+xml', '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf',
}
RESULTS_DIR = 'scoutsuite-results'
RESULTS_PREFIX = 'scoutsuite_results_'


def _parts(route):
    try:
        parts = tuple(unquote(segment, errors='strict') for segment in route.split('/'))
    except UnicodeError:
        raise ResponseError(404) from None
    if any(segment in {'', '.', '..'} or any(character in segment for character in '/\\:\x00') for segment in parts):
        raise ResponseError(404)
    return parts


class ReportFiles:
    """One named HTML report, its assets and viewer sidecars."""

    def __init__(self, database):
        self.database = Path(database).resolve()
        folder = self.database.parent
        self.root = folder.parent if folder.name == RESULTS_DIR else folder
        stem = self.database.stem
        name = stem.removeprefix(RESULTS_PREFIX) if stem.startswith(RESULTS_PREFIX) else 'report'
        self.page = name + '.html'
        self.page_url = quote(self.page)

    def _media_type(self, parts):
        if parts == (self.page,):
            return 'text/html; charset=utf-8'
        if parts[0].startswith('inc-') and len(parts) >= 2:
            return MEDIA_TYPES.get(Path(parts[-1]).suffix.lower())
        if len(parts) == 2 and parts[0] == RESULTS_DIR and parts[1].endswith(('-exceptions.js', '-errors.js')):
            return MEDIA_TYPES['.js']
        return None

    def response(self, route):
        parts = _parts(route)
        media_type = self._media_type(parts)
        if media_type is None:
            raise ResponseError(404)
        try:
            path = self.root.joinpath(*parts).resolve()
            target = path.relative_to(self.root).parts
            if not target or target[0] != parts[0] or self._media_type(target) != media_type or not path.is_file():
                raise ResponseError(404)
            with path.open('rb') as source:
                body = source.read(MAX_RESPONSE_BYTES + 1)
        except (OSError, RuntimeError, ValueError):
            raise ResponseError(404) from None
        if len(body) > MAX_RESPONSE_BYTES:
            raise ResponseError(413, 'Report file exceeds size limit')
        return media_type, body
