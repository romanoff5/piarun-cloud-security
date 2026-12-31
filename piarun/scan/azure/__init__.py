"""Isolated, opt-in assessment of verified Azure Public subscriptions. Nothing registers or selects it."""

from piarun.scan.azure.assessment import AssessmentRequest, AzureAssessment, assess_azure
from piarun.scan.azure.catalogue import AZURE_CATALOG
from piarun.scan.azure.object_index import RelationStatus
from piarun.scan.azure.relations import Relation
from piarun.scan.azure.source import AzureSource

__all__ = ['AZURE_CATALOG', 'AssessmentRequest', 'AzureAssessment', 'AzureSource', 'Relation', 'RelationStatus',
           'assess_azure']
