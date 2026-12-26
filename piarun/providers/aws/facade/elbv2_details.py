"""What load balancers send traffic to and what protects them. Every detail says whether it could be read."""
from piarun.providers.aws import AWSBaseFacade, AWSFacadeUtils, report_failure, run_concurrently

PAGE_LIMIT, GROUP_LIMIT, TARGET_LIMIT = 20, 1000, 10000
HEALTH_CHECK = ('HealthCheckEnabled', 'HealthCheckProtocol', 'HealthCheckPort', 'HealthCheckPath',
                'HealthCheckIntervalSeconds', 'HealthCheckTimeoutSeconds', 'HealthyThresholdCount',
                'UnhealthyThresholdCount', 'Matcher')


def _pages(request, key, **parameters):
    """Every entry of a list. More pages than expected, a repeated marker or a malformed page is an error."""
    entries, seen = [], set()
    for _ in range(PAGE_LIMIT):
        page = request(**parameters, PageSize=100)
        rows = page.get(key) if isinstance(page, dict) else None
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f'Malformed{key}')
        entries.extend(rows)
        marker = page.get('NextMarker')
        if not marker:
            return entries
        if not isinstance(marker, str) or marker in seen:
            raise ValueError(f'Invalid{key}Pagination')
        seen.add(marker)
        parameters['Marker'] = marker
    raise ValueError(f'{key}PageLimit')


def _arn(entry, key):
    arn = entry.get(key)
    if not isinstance(arn, str) or not arn:
        raise ValueError(f'Malformed{key}')
    return arn


def _targets(client, arn):
    """Every registered target of a group. Each one needs its health."""
    detail = client.describe_target_health(TargetGroupArn=arn)
    rows = detail.get('TargetHealthDescriptions') if isinstance(detail, dict) else None
    if not isinstance(rows, list) or len(rows) > TARGET_LIMIT:
        raise ValueError('MalformedTargetHealth')
    for row in rows:
        if not isinstance(row, dict) or any(not isinstance(row.get(key), dict) for key in ('Target', 'TargetHealth')):
            raise ValueError('MalformedTargetDescription')
    return [{'id': row['Target'].get('Id'), 'port': row['Target'].get('Port'),
             'health_state': row['TargetHealth'].get('State'), 'health_reason': row['TargetHealth'].get('Reason'),
             'health_description': row['TargetHealth'].get('Description')}
            for row in rows]


def _target_groups(client, load_balancer_arn):
    groups = _pages(client.describe_target_groups, 'TargetGroups', LoadBalancerArn=load_balancer_arn)
    if len(groups) > GROUP_LIMIT:
        raise ValueError('TargetGroupCountLimit')
    # Retain health-check configuration and each target's diagnostic state/reason. A response-code mismatch is
    # a symptom, not proof that the configured path is wrong.
    return [{'arn': _arn(group, 'TargetGroupArn'), 'name': group.get('TargetGroupName'),
             'target_type': group.get('TargetType'), 'protocol': group.get('Protocol'),
             'protocol_version': group.get('ProtocolVersion'), 'port': group.get('Port'),
             'vpc_id': group.get('VpcId'), 'health_check': {key: group.get(key) for key in HEALTH_CHECK},
             'registered_targets': _targets(client, group['TargetGroupArn'])} for group in groups]


class ELBv2DetailsFacade(AWSBaseFacade):
    def _client(self, service, region):
        return AWSFacadeUtils.get_client(service, self.session, region)

    async def get_web_acl_for_load_balancer(self, region: str, arn: str):
        """Read-only wafv2:GetWebACLForResource; returns (associated|none|unknown, acl summary)."""
        client = self._client('wafv2', region)
        if client is None:
            return 'unknown', None
        try:
            response = await run_concurrently(lambda: client.get_web_acl_for_resource(ResourceArn=arn))
        except Exception as e:
            AWSFacadeUtils.record_listing_failure('elbv2', e, 'GetWebACLForResource')
            report_failure(f'Failed to get the WAF web ACL of an ELBv2 load balancer: {e}')
            return 'unknown', None
        acl = response.get('WebACL') if isinstance(response, dict) else None
        if acl is None:
            return 'none', None
        if not isinstance(acl, dict) or not isinstance(acl.get('ARN'), str):
            AWSFacadeUtils.record_listing_failure('elbv2', ValueError(), 'MalformedWebACLForResource')
            return 'unknown', None
        return 'associated', {'arn': acl['ARN'], 'name': acl.get('Name'), 'id': acl.get('Id')}

    async def get_prefix_list_names(self, region: str, names: list):
        """Map managed prefix list IDs to names for the given names; None when unreadable."""
        cache = self.__dict__.setdefault('_prefix_list_names', {})
        if region in cache:
            return cache[region]
        client = self._client('ec2', region)
        result = None
        if client is not None:
            try:
                response = await run_concurrently(lambda: client.describe_managed_prefix_lists(
                    Filters=[{'Name': 'prefix-list-name', 'Values': list(names)}]))
                result = {row['PrefixListId']: row['PrefixListName'] for row in response.get('PrefixLists', [])
                          if isinstance(row, dict) and 'PrefixListId' in row and 'PrefixListName' in row}
            except Exception as e:
                AWSFacadeUtils.record_listing_failure('elbv2', e, 'DescribeManagedPrefixLists')
                report_failure(f'Failed to describe managed prefix lists: {e}')
        cache[region] = result
        return result

    async def _inventory(self, region, collect, operation, subject):
        """('complete', result), or ('unknown', []) with a gap: an unread list never looks like an empty one."""
        client = self._client('elbv2', region)
        if client is None:
            return 'unknown', []
        try:
            return 'complete', await run_concurrently(lambda: collect(client))
        except Exception as error:
            AWSFacadeUtils.record_listing_failure('elbv2', error, operation)
            report_failure(f'Unable to verify {subject}: {type(error).__name__}')
            return 'unknown', []

    async def get_target_group_inventory(self, region, load_balancer_arn):
        """Registered instance/IP targets of the LB; UNKNOWN on denied or truncated API."""
        return await self._inventory(region, lambda client: _target_groups(client, load_balancer_arn),
                                     'DescribeTargetGroupsOrHealth', 'ELBv2 target groups')

    async def get_listener_certificate_inventory(self, region, listener_arn):
        """All HTTPS listener certificates, including non-default SNI attachments."""
        def collect(client):
            rows = _pages(client.describe_listener_certificates, 'Certificates', ListenerArn=listener_arn)
            return list(dict.fromkeys(_arn(row, 'CertificateArn') for row in rows))
        return await self._inventory(region, collect, 'DescribeListenerCertificates', 'listener certificates')
