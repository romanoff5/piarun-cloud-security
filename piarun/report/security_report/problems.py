"""What can be wrong with a file or a transfer. A message names the place and the problem, never a value or a certificate."""
from __future__ import annotations


class ContractError(ValueError):
    """Something that integration contract v1 does not allow. where: names and numbers of fields, or a rule ID."""

    def __init__(self, where: str, problem: str) -> None:
        self.where, self.problem = where, problem
        super().__init__(f'{ascii(where)[1:-1]}: {problem}')


class NotSent(Exception):
    """The transfer ended before a request was sent. The receiver has nothing."""


class Refused(Exception):
    """The receiver answered that it did not import the file."""


class Unconfirmed(Exception):
    """Nobody knows whether the receiver imported the file. The same file may be sent again to the same assessment."""
