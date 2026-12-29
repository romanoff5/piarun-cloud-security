"""How steps go through an inventory, so that one damaged resource costs only itself."""
from contextlib import contextmanager

from piarun.providers.aws import report_failure
from piarun.providers.run_context import get_current_run_context

EMPTY = 'empty'
MISSING = 'missing'


def failure_count():
    """How many failures this run has so far. 0 without a run: then nothing records them."""
    run = get_current_run_context()
    return 0 if run is None else len(run.errors)


def _report(subject, error):
    report_failure(f'{subject} could not be joined: {type(error).__name__}: {error}')


@contextmanager
def reported(subject):
    """An error inside becomes a message, and the program goes on after the block. subject: what is not joined then."""
    try:
        yield
    except Exception as error:
        _report(subject, error)


def _check(node, names, fails):
    has_fields = names and names[0] != '*'  # A service, a Region or a VPC, and not a dictionary of resources.
    if node is None or fails == EMPTY and has_fields and node == {}:
        raise ValueError(f'the inventory has {node} in place of the data')


def join_each(what, inventory, path, join, fails=None):
    """Call join(keys, resource) for every resource at a path, such as `regions.*.vpcs.*.subnets.*`.

    keys: what stands for each `*`. A failure costs only the part of the inventory under the last key, and the message names
    it after `what`. None is always a failure.
    fails: what is one too. EMPTY: a service, Region or VPC without any field, because a collected one has fields.
    MISSING: any name of the path that is missing. Otherwise there is nothing then.
    """
    def visit(node, names, keys):
        _check(node, names, fails)
        if not names:
            join(keys, node)
        elif names[0] == '*':
            for key, child in node.items():
                try:
                    visit(child, names[1:], (*keys, key))
                except Exception as error:
                    _report(f'{what} {"/".join(map(str, (*keys, key)))}', error)
        elif fails == MISSING or names[0] in node:
            visit(node[names[0]], names[1:], keys)

    with reported(what):
        visit(inventory, path.split('.'), ())
