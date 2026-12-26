"""The base of AWS modules from piarun for the inherited program: the same objects, until the modules move to piarun."""
from piarun.providers.aws import (
    AWSBaseFacade, AWSCompositeResources, AWSFacadeUtils, AWSResources, DENIED_CODES, IncompleteList, Product,
    RegionResources, Regions, build_region_list, ec2_classic, format_arn, get_and_set_concurrently, get_aws_account_id,
    get_caller_identity, get_keys, get_name, get_non_provider_id, get_partition_name, map_concurrently,
    normalize_policy_statements, report_failure, run_concurrently, signed_in_session)

__all__ = ['AWSBaseFacade', 'AWSCompositeResources', 'AWSFacadeUtils', 'AWSResources', 'DENIED_CODES', 'IncompleteList',
           'Product', 'RegionResources', 'Regions', 'build_region_list', 'ec2_classic', 'format_arn',
           'get_and_set_concurrently', 'get_aws_account_id', 'get_caller_identity', 'get_keys', 'get_name',
           'get_non_provider_id', 'get_partition_name', 'map_concurrently', 'normalize_policy_statements', 'report_failure',
           'run_concurrently', 'signed_in_session']
