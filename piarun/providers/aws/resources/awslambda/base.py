"""Lambda: the functions of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.awslambda.functions import Functions


class Lambdas(Regions):
    _children = [(Functions, 'functions')]

    def __init__(self, facade):
        super().__init__('lambda', facade)
