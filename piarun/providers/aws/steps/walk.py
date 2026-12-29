"""How steps go through an inventory, so that one damaged resource costs only itself."""
from contextlib import contextmanager

from piarun.providers.aws import report_failure


@contextmanager
def reported(subject):
    """An error inside becomes a message, and the program goes on after the block. subject: what is not joined then."""
    try:
        yield
    except Exception as error:
        report_failure(f'{subject} could not be joined: {type(error).__name__}: {error}')


def join_each(what, inventory, path, join, empty_fails=False):
    """Call join(keys, resource) for every resource at a path, such as `regions.*.vpcs.*.subnets.*`.

    keys: what stands for each `*`. A name that is missing on the way is no failure: there is nothing. Anything that is None
    is one. A failure costs only the part of the inventory under the last key, and the message names it after `what`.
    empty_fails: whether a service, Region or VPC without any field is a failure too, because a collected one has fields.
    """
    def visit(node, names, keys):
        if node is None or empty_fails and node == {} and names and names[0] != '*':
            raise ValueError(f'the inventory has {node} in place of the data')
        if not names:
            join(keys, node)
        elif names[0] == '*':
            for key, child in node.items():
                place = (*keys, key)
                with reported(f'{what} {"/".join(map(str, place))}'):
                    visit(child, names[1:], place)
        elif names[0] in node:
            visit(node[names[0]], names[1:], keys)

    with reported(what):
        visit(inventory, path.split('.'), ())
