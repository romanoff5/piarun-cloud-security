"""Whether instances need IMDSv2: the default of the account, and the setting of an instance."""
from piarun.model.instance_metadata import classify_imds_v2
from piarun.providers.aws.resources.ec2.p2_checks import assess_account_imds_defaults

IN_REPORT = {'secure': 'required', 'insecure': 'optional', 'not_applicable': 'disabled', 'unknown': 'unknown'}


def imds_v2_status(instance):
    """Needs `metadata_options` of the resource."""
    return IN_REPORT[classify_imds_v2(instance)]


async def account_imds(facade, region):
    """The settings of the account for new instances. Not readable: unknown."""
    defaults = await facade.get_instance_metadata_defaults(region)
    return {'account_imds_defaults': {
                'HttpTokens': defaults.get('HttpTokens'),
                'HttpTokensEnforced': defaults.get('HttpTokensEnforced')
            } if isinstance(defaults, dict) else {},
            'account_imds_default_status': assess_account_imds_defaults(defaults)}
