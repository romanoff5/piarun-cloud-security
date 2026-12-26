"""What differs between the runs of two reports and can change findings without any change in the account."""


def engine_of(results):
    """The engine that evaluated the rules. Only a report from before ticket 99 of PCI-04 lacks its name."""
    run = results.get('last_run')
    parameters = run.get('run_parameters') if isinstance(run, dict) else None
    return parameters.get('engine') or 'inherited' if isinstance(parameters, dict) else 'inherited'


def warnings_about(before, after):
    """Warnings for the reader of a comparison of two reports."""
    runs = [{**(results.get('last_run') or {}), 'engine': engine_of(results)} for results in (before, after)]
    warnings = [f'{name} differs: {runs[0].get(key)} -> {runs[1].get(key)}'
                for name, key in (('Scanner version', 'version'), ('Ruleset', 'ruleset_name'), ('Rule engine', 'engine'))
                if runs[0].get(key) != runs[1].get(key)]
    if str(runs[0].get('time') or '') > str(runs[1].get('time') or ''):
        warnings.append('The first report is newer than the second')
    return warnings
