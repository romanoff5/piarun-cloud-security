"""
This module provides some abstract classes for representing a hierarchical structure.
Especially since all cloud providers (AWS, Azure and GCP for now) organize their resources (virtual machines,
databases, load balancers, user accounts and so on...) with some kind of hierarchy, these classes may be
used to reflect that.
"""

import abc
import asyncio
import re

from ScoutSuite.core.console import print_exception
from ScoutSuite.core.run_context import current_service, get_current_run_context, safe_collection_issue_code


def record_failure(child_name, region, message):
    """Log an error and a collection gap: missing resources must not look like an empty inventory."""
    context, service = get_current_run_context(), current_service.get()
    if context is not None and service is not None:
        context.record_collection_issue(
            'failed', service, safe_collection_issue_code(f'ResourceFetchFailed.{child_name}'),
            region=region if isinstance(region, str) and re.fullmatch(r'[A-Za-z0-9-]{1,64}', region) else None)
    print_exception(message)


async def call(child_name, child):
    """Calls the child class and implements async error handling."""
    try:
        await child()
    except Exception as e:
        record_failure(child_name, getattr(getattr(child, '__self__', None), 'region', None),
                       f'Failed to call {child.__name__}() for resource {child_name}: {e}')


async def run_all(coroutines):
    """Run coroutines concurrently until all have ended, then raise the first error. Cancellation reaches all of them."""
    for result in await asyncio.gather(*coroutines, return_exceptions=True):
        if isinstance(result, BaseException):
            raise result


class Resources(dict, metaclass=abc.ABCMeta):
    """This is the base class of a hierarchical structure. Everything is basically `Resources`.
    It stores in its internal dictionary instances of a given type of resources, with instance ids as keys and
    instance configurations (which store other nested resources) as values.
    """

    def __init__(self, service_facade):
        self.facade = service_facade

        super().__init__()

    @abc.abstractmethod
    async def fetch_all(self, **kwargs):
        """Fetches, parses and stores instances of a given type of resources from a cloud provider API.

        :param kwargs:
        :return:
        """
        raise NotImplementedError()


class CompositeResources(Resources, metaclass=abc.ABCMeta):
    """This class represents a node in the hierarchical structure. As inherited from `Resources`, it still \
    stores instances of a given type of resources internally but also stores some kind of nested resources \
    referred to as its 'children'.
    """

    @property
    @abc.abstractmethod
    def _children(self):
        """A class that inherits from 'CompositeResources' should define a private '_children' attribute, typically a
        list of `Resources` classes. That is enforced by this abstract property.
        """
        raise NotImplementedError

    async def _fetch_children_of_all_resources(self, resources: dict, scopes: dict):
        """ This method iterates through a collection of resources and fetches all children of each resource, in a
        concurrent way.

        :param resources: list of (composite) resources
        :param scopes: dict that maps resource parent keys to scopes (dict) that should be used to retrieve children
        of each resource.
        """
        if len(resources) == 0:
            return

        await run_all([
            self._fetch_children(resource_parent=resource_parent, scope=scopes[resource_parent_key])
            for resource_parent_key, resource_parent in resources.items()])

    async def _fetch_children(self, resource_parent: object, scope: dict = {}):
        """This method fetches all children of a given resource (the so called 'resource_parent') by calling fetch_all
        method on each child defined in '_children' and then stores the fetched resources in `resource_parent` under
        the key associated with the child. It also creates a "<child_name>_count" entry for each child.

        :param resource_parent: The resource in which the children will be stored.
        :param scope: The scope passed to the children constructors.
        """
        region = scope.get('region')
        children = []
        for child_class, child_name in self._children:
            try:
                children.append((child_class(self.facade, **scope), child_name))
            except Exception as e:
                record_failure(child_name, region, f'Failed to create {child_class.__name__} for resource {child_name}: {e}')
                self._store_child(resource_parent, {}, child_name)  # Later stages read the key and its count.

        await run_all([call(child_name, child.fetch_all) for child, child_name in children])

        for child, child_name in children:
            try:
                self._store_child(resource_parent, child, child_name)
            except Exception as e:
                record_failure(child_name, region, f'Failed to store resource {child_name}: {e}')

    @staticmethod
    def _store_child(resource_parent, child, child_name):
        if child_name is None:
            resource_parent.update(child)
            return
        if resource_parent.get(child_name) is None:
            resource_parent[child_name] = {}
            resource_parent[child_name + '_count'] = 0

        resource_parent[child_name].update(child)
        resource_parent[child_name + '_count'] += len(child)
