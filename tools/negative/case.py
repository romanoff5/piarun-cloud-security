"""What a negative check is: a deliberate violation, the gate that must notice it, and the words of its message."""
from typing import Callable, NamedTuple

Edit = str | None | Callable[[str], str]  # New content, None to delete the file, or a change of its content.


class Case(NamedTuple):
    """kind: violation (the code breaks a rule), tampering (a limit or record is loosened) or input (it cannot be judged)."""
    gate: str
    kind: str
    name: str
    edits: dict[str, Edit]
    message: str
    arguments: tuple[str, ...] = ()
    alone: bool = True  # False: applied with others of its gate. Then the message must name the file of this case.
    passes: bool = False  # A counterexample that the gate must accept.
