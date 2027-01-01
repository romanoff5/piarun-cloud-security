"""The scripts of the report viewer: what none of them may use. tools/verify_report_frame.py runs them."""
import re

import pytest

from piarun.report.page import SCRIPTS, SOURCE


# Each of them makes markup or code from a text, and texts come from a cloud account.
FORBIDDEN = re.compile(
    r'\.(?:inner|outer)HTML\b|insertAdjacentHTML|\.write(?:ln)?\(|\beval\(|\bFunction\(|srcdoc|createContextualFragment'
    r'|DOMParser|\bimport\(|set(?:Timeout|Interval)\(\s*[\'"`]|javascript:', re.IGNORECASE)


@pytest.mark.parametrize('name', SCRIPTS)
def test_no_text_becomes_markup_or_code(name):
    assert FORBIDDEN.findall((SOURCE / name).read_text(encoding='utf-8')) == []


@pytest.mark.parametrize('line', [
    'a.innerHTML = b', 'a.outerHTML+=b', 'a.insertAdjacentHTML("x", b)', 'document.write(b)', 'eval(b)', 'new Function(b)',
    "setTimeout('b()', 1)", 'f.srcdoc = b', "a.href = 'javascript:b'"])
def test_the_search_finds_each(line):
    assert FORBIDDEN.search(line)


@pytest.mark.parametrize('name', SCRIPTS)
def test_a_script_is_strict_and_loads_without_a_module(name):
    """A browser loads no JavaScript module from file://."""
    text = (SOURCE / name).read_text(encoding='utf-8')
    assert "'use strict'" in text and not re.search(r'^\s*(?:import|export)\b', text, re.MULTILINE)
