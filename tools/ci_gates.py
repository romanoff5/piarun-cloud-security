"""The checks of the source code that the CI runs after flake8, as (script, arguments)."""


def gates(system, base):
    """base: the commit that the ratchets compare with."""
    ratchet = ('check', '--base', base)
    # These read Git objects only and give the same on each system, but take four times as long on Windows.
    of_history = [('tools/pci_inherited_lines.py', *ratchet), ('tools/pci_rule_texts.py',), ('tools/compare_rules.py',)]
    return [('tools/architecture_ratchet.py', *ratchet), *of_history * (system == 'Linux')]
