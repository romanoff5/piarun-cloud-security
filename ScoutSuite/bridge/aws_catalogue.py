"""The catalogue of AWS services from piarun, for the program."""
from importlib import import_module

from piarun.providers.aws.catalogue import other_names, services, services_of
from piarun.providers.aws.catalogue.classes import CLASSES, FACADES
from piarun.providers.aws.catalogue.menu import menu

__all__ = ['CLASSES', 'FACADES', 'installed_class', 'menu', 'other_names', 'services', 'services_of']


def installed_class(module, name):
    """A class that a private installation can add, or None without its module. A module that does not load is an error."""
    try:
        found = import_module(module)
    except ModuleNotFoundError as error:
        # The module or a folder on the way to it is not there. Anything else is something that the module needs.
        if error.name != module and not module.startswith(f'{error.name}.'):
            raise
        return None
    return getattr(found, name)
