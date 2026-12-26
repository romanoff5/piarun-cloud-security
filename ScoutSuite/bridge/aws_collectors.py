"""The collectors of AWS services from piarun, for the modules of the inherited program that still use them."""
from piarun.providers.aws import statement_limits
from piarun.providers.aws.address_ranges import ANYWHERE, covers_everything, sources_of_everyone, whole_internet
from piarun.providers.aws.statement_limits import ALL_CALLERS, denied_callers, SOME_CALLERS

__all__ = [
    'ALL_CALLERS', 'ANYWHERE', 'SOME_CALLERS', 'covers_everything', 'denied_callers', 'sources_of_everyone',
    'statement_limits', 'whole_internet']
