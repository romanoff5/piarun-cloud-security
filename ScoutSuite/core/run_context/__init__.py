"""The run context moved to piarun with ticket 22. This path stays for its users until they move too.

A folder and not a file, so that Git and the architecture ratchet recognise the move.
"""
from ScoutSuite.bridge.run_context import (
    CollectionStatus, RunContext, current_service, get_current_run_context, is_complete, is_success, safe_collection_issue_code)

__all__ = ['CollectionStatus', 'RunContext', 'current_service', 'get_current_run_context', 'is_complete', 'is_success',
           'safe_collection_issue_code']
