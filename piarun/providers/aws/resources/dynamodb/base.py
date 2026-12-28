"""DynamoDB: the tables of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.dynamodb.tables import Tables


class DynamoDB(Regions):
    _children = [(Tables, 'tables')]

    def __init__(self, facade):
        super().__init__('dynamodb', facade)
