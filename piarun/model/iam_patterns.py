"""What the patterns of IAM policies match: `*` is any text and `?` is one character."""
from functools import lru_cache


@lru_cache(maxsize=4096)
def _places_after(pattern, text):
    """How far a pattern can be when it has read the text: the positions in it from which the rest can go on."""
    places = _with_skipped_stars(pattern, {0})
    for char in text:
        places = _with_skipped_stars(pattern, {
            place if pattern[place] == '*' else place + 1
            for place in places if place < len(pattern) and pattern[place] in ('*', '?', char)})
        if not places:
            break
    return places


def _with_skipped_stars(pattern, places):
    """Also the places after each `*`, because it can stand for no text."""
    found = set(places)
    for place in places:
        while place < len(pattern) and pattern[place] == '*':
            place += 1
            found.add(place)
    return found


def matches(pattern, text):
    return len(pattern) in _places_after(pattern, text)


def matches_below(pattern, prefix):
    """Whether some text that starts with the prefix matches."""
    return bool(_places_after(pattern, prefix))


def matches_all_below(pattern, prefix):
    """Whether every text that starts with the prefix matches."""
    return any(pattern[place:].strip('*') == '' and place < len(pattern) for place in _places_after(pattern, prefix))
