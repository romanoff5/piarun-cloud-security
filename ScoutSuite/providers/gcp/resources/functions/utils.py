from ScoutSuite.providers.utils import is_secret


def without_values(environment_variables):
    """Names of the variables. Their values may be secrets and are not kept."""
    return {name: '[redacted]' for name in environment_variables}


def get_environment_secrets(environment_variables):
    """Kind of secret and name of the variable for each match, without the matched text."""
    found = []
    for name, value in environment_variables.items():
        for text in (name, value):
            match = is_secret(text)
            if match:
                found.append(f'{match.partition(": ")[0]} in {name}')
    return found
