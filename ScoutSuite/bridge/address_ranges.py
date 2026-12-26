"""Address ranges from piarun without the AWS collectors, because the evidence of saved reports needs no SDK."""
from piarun.model.address_ranges import whole_internet

__all__ = ['whole_internet']
