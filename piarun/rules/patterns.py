"""Patterns of names in AWS policies: * is any text, ? is one character.

https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_elements_action.html
"""
from __future__ import annotations


def covers(pattern: str, name: str) -> bool:
    """Whether a pattern of IAM means the whole name: * is any text, ? is one character. The name can be a pattern, too.

    It needs no more steps than both lengths multiplied, however the pattern looks.
    """
    at, star, again = 0, -1, 0
    place = 0
    while place < len(name):
        if at < len(pattern) and pattern[at] == '*':
            star, again, at = at, place, at + 1
        elif at < len(pattern) and (pattern[at] == name[place] or pattern[at] == '?' and name[place] != '*'):
            at, place = at + 1, place + 1
        elif star >= 0:
            again += 1
            at, place = star + 1, again
        else:
            return False
    return not pattern[at:].strip('*')


def overlap(one: str, two: str) -> bool:
    """Whether there is a name that both patterns mean. s3:Get* and s3:*Object have some in common."""
    if not any(sign in text for text in (one, two) for sign in '*?'):
        return one == two
    if '*' not in two and '?' not in two:
        return covers(one, two)
    reached = {0}  # Places in the second pattern that can be reached with the part of the first one so far.
    for sign in (*one, ''):
        reached = _skipped(reached, two)
        if not sign:
            break
        if sign == '*':
            reached = set(range(min(reached), len(two) + 1)) if reached else reached
        else:
            reached = {after for place in reached if place < len(two) for after in _after(two, place, sign)}
    return len(two) in reached


def _skipped(places: set[int], pattern: str) -> set[int]:
    """The places, and those behind each * that follows, because it can mean nothing."""
    found = set(places)
    for place in places:
        while place < len(pattern) and pattern[place] == '*':
            place += 1
            found.add(place)
    return found


def _after(pattern: str, place: int, sign: str) -> tuple[int, ...]:
    """Where the pattern goes on after one character of the other one, which can be ?."""
    if pattern[place] == '*':
        return (place,)
    return (place + 1,) if '?' in (sign, pattern[place]) or sign == pattern[place] else ()
