"""How the reusable test suites run: every check has a name, and an error in a check is a problem and not an end."""


def problems_of(checks):
    """Names of the checks that do not hold. checks: {what is promised: function that returns whether it is true}."""
    found = []
    for name, check in checks.items():
        try:
            if not check():
                found.append(name)
        except Exception as error:
            found.append(f'{name}: {type(error).__name__}: {error}')
    return found
