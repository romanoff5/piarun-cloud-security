"""What the collectors of AWS services share: signing in, requests, pages, gaps, names and the inventory tree."""
from piarun.providers.aws.concurrency import get_and_set_concurrently, map_concurrently, run_concurrently
from piarun.providers.aws.gaps import DENIED_CODES, IncompleteList, report_failure
from piarun.providers.aws.identifiers import get_non_provider_id
from piarun.providers.aws.identity import format_arn, get_aws_account_id, get_caller_identity, get_partition_name
from piarun.providers.aws.inventory import AWSCompositeResources, AWSResources, RegionResources, Regions
from piarun.providers.aws.names import ec2_classic, get_keys, get_name
from piarun.providers.aws.pages import AWSBaseFacade, AWSFacadeUtils
from piarun.providers.aws.policies import normalize_policy_statements
from piarun.providers.aws.region_list import build_region_list
from piarun.providers.aws.sign_in import Product, signed_in_session

__all__ = ['AWSBaseFacade', 'AWSCompositeResources', 'AWSFacadeUtils', 'AWSResources', 'DENIED_CODES', 'IncompleteList',
           'Product', 'RegionResources', 'Regions', 'build_region_list', 'ec2_classic', 'format_arn',
           'get_and_set_concurrently', 'get_aws_account_id', 'get_caller_identity', 'get_keys', 'get_name',
           'get_non_provider_id', 'get_partition_name', 'map_concurrently', 'normalize_policy_statements', 'report_failure',
           'run_concurrently', 'signed_in_session']
