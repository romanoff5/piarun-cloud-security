"""Independent, read-only Azure Public foundation."""

from piarun.providers.azure.credentials import AzureCredential
from piarun.providers.azure.evidence import Subscription
from piarun.providers.azure.http import AzureHttpTransport
from piarun.providers.azure.manifest import OPERATIONS, ReadOperation
from piarun.providers.azure.operations import AzureOperations, ReadResult
from piarun.providers.azure.options import PUBLIC, AzureError, CredentialMode, CredentialOptions, SubscriptionScope
from piarun.providers.azure.request import OperationLimits
from piarun.providers.azure.selection import AzureFoundationProvider, SubscriptionSelection, select_subscriptions
from piarun.providers.azure.transport import HttpRequest, HttpResponse, ResponseTooLarge, Transport

__all__ = [
    'OPERATIONS', 'PUBLIC', 'AzureCredential', 'AzureError', 'AzureFoundationProvider', 'AzureHttpTransport',
    'AzureOperations',
    'CredentialMode', 'CredentialOptions', 'HttpRequest', 'HttpResponse', 'OperationLimits', 'ReadOperation',
    'ReadResult', 'ResponseTooLarge', 'Subscription', 'SubscriptionScope', 'SubscriptionSelection', 'Transport',
    'select_subscriptions',
]