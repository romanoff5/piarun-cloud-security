"""The offline export: one results file in, one integration file out."""
from __future__ import annotations

import dataclasses
import os
from pathlib import Path
import re
from typing import Any
import uuid

from piarun.contracts.saved_file import read_saved_file
from piarun.report.security_report.mapping import to_document
from piarun.report.security_report.private_file import write_private
from piarun.report.security_report.problems import ContractError
from piarun.report.security_report.submission import Submission, from_document


@dataclasses.dataclass(frozen=True, slots=True)
class Exported:
    submission: Submission
    left_out: int


def _checked(document: dict[str, Any]) -> Submission:
    """A message names the rule as well, because nobody can look up a number in a file that was not written."""
    try:
        return from_document(document)
    except ContractError as error:
        if found := re.match(r'findings\[(\d+)\]', error.where):
            raise ContractError(f'{error.where} ({document["findings"][int(found[1])]["rule_id"]})', error.problem) from None
        raise


def export(results: Path, output: Path, replace: bool = False) -> Exported:
    """Read saved results and write them as contract v1. It needs no provider, no credentials and no network.

    Each call makes a new batch. Raises SchemaError or ContractError for results that cannot be exported, FileExistsError for
    an output that exists, and OSError. After an error there is no new file, and an earlier one is as it was.
    """
    if output.exists() and results.exists() and os.path.samefile(results, output):
        raise ContractError('output', 'is the results file itself')
    mapped = to_document(read_saved_file(results), str(uuid.uuid4()))
    submission = _checked(mapped.document)
    write_private(output, submission.content, replace)
    return Exported(submission, mapped.left_out)
