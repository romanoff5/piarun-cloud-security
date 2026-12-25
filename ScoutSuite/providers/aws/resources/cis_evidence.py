"""P6-E: evidence for CIS checks that need more than one collected field.

Everything here is derived from data other collectors already stored; no AWS API is called. A
status is "unknown" whenever the stored data cannot settle the question.
"""
import ipaddress

REMOTE_ADMIN_PORTS = {'TCP': (22, 3389), 'UDP': (3389,)}
CIFS_PORTS = {'TCP': (445,)}
ANYWHERE = {4: '0.0.0.0/0', 6: '::/0'}
S3_OBJECT = 'AWS::S3::Object'


def annotate_cis_evidence(services, service_list, account_id=None):
    """Idempotent, so a saved report can be evaluated again."""
    if 'ec2' in service_list:
        for region in _regions(services, 'ec2').values():
            for vpc in _values(region.get('vpcs')):
                for group in _values(vpc.get('security_groups')):
                    group.update(security_group_exposure(group))
    if 'vpc' in service_list:
        for region in _regions(services, 'vpc').values():
            for vpc in _values(region.get('vpcs')):
                vpc['flow_log_status'] = vpc_flow_log_status(vpc, region.get('flow_logs'), account_id)
                for acl in _values(vpc.get('network_acls')):
                    acl.update(network_acl_exposure(acl))
    if 's3' in service_list:
        trails = _regions(services, 'cloudtrail') if 'cloudtrail' in service_list else {}
        for bucket in _values((services.get('s3') or {}).get('buckets')):
            for kind in ('read', 'write'):
                bucket[f'object_{kind}_logging_status'], bucket[f'object_{kind}_logging_trails'] = (
                    bucket_object_logging(bucket, trails, kind))
    if 'iam' in service_list and services.get('iam'):
        iam = services['iam']
        iam['support_access'] = {'support': support_access(iam)}
        for user in _values(iam.get('users')):
            # Attached policies reach a user only through the policy list.
            user['managed_policy_collection_status'] = 'complete' if _policies_complete(iam) else 'unknown'
    if 'accessanalyzer' in service_list:
        for region in _regions(services, 'accessanalyzer').values():
            region['external_access_analyzer_status'] = external_analyzer_status(region)


def _regions(services, service):
    regions = (services.get(service) or {}).get('regions')
    return {name: value for name, value in regions.items() if isinstance(value, dict)} if isinstance(regions, dict) else {}


def _values(resources):
    return [value for value in resources.values() if isinstance(value, dict)] if isinstance(resources, dict) else []


# --- Network exposure ---

def _covers_everything(networks, version):
    """True if the networks together are the whole address space, such as two /1 halves."""
    collapsed = list(ipaddress.collapse_addresses(networks))
    return collapsed == [ipaddress.ip_network(ANYWHERE[version])]


def _port_range(text):
    first, _, last = str(text).partition('-')
    return int(first), int(last or first)


def _transports(protocol):
    return {'ALL': ('TCP', 'UDP'), 'TCP': ('TCP',), '6': ('TCP',), 'UDP': ('UDP',), '17': ('UDP',)}.get(
        str(protocol).upper(), ())


def security_group_exposure(group):
    """Which sensitive ports the ingress rules open to every IPv4 or IPv6 address."""
    result = {}
    for name, wanted in (('remote_admin', REMOTE_ADMIN_PORTS), ('cifs', CIFS_PORTS)):
        for version in (4, 6):
            status, ports = _security_group_ports(group, wanted, version)
            result[f'{name}_ipv{version}_status'] = status
            result[f'{name}_ipv{version}_open_ports'] = ports
    return result


def _security_group_ports(group, wanted, version):
    ingress = (group.get('rules') or {}).get('ingress')
    if not isinstance(ingress, dict) or not isinstance(ingress.get('protocols'), dict):
        return 'unknown', []
    open_ports, unresolved = [], False
    for transport, numbers in wanted.items():
        for number in numbers:
            networks = []
            for protocol, entry in ingress['protocols'].items():
                if transport not in _transports(protocol):
                    continue
                for port, grants in (entry.get('ports') or {}).items():
                    try:
                        first, last = _port_range(port)
                        if not first <= number <= last:
                            continue
                        sources = [ipaddress.ip_network(cidr['CIDR'], strict=False) for cidr in grants.get('cidrs') or []]
                    except (KeyError, TypeError, ValueError):
                        unresolved = True
                        continue
                    networks += [source for source in sources if source.version == version]
                    # The addresses behind a managed prefix list are not collected.
                    unresolved = unresolved or bool(grants.get('prefix_lists'))
            if networks and _covers_everything(networks, version):
                open_ports.append(f'{transport} {number}')
    return ('open' if open_ports else 'unknown' if unresolved else 'closed'), open_ports


def network_acl_exposure(acl):
    """Remote administration ports that the ACL accepts from every IPv4 or IPv6 address.

    Rules apply in numeric order. A deny for part of the internet does not close a port.
    """
    rules = (acl.get('rules') or {}).get('ingress')
    if not isinstance(rules, dict):
        return {'remote_admin_ingress_status': 'unknown', 'remote_admin_open_ports': []}
    open_ports = []
    try:
        ordered = [(rule['RuleAction'], _transports(rule['protocol']), _port_range(rule['port_range']),
                    ipaddress.ip_network(rule['CidrBlock'], strict=False))
                   for _, rule in sorted(rules.items(), key=lambda item: int(item[0]))]
    except (KeyError, TypeError, ValueError):
        return {'remote_admin_ingress_status': 'unknown', 'remote_admin_open_ports': []}
    for transport, numbers in REMOTE_ADMIN_PORTS.items():
        for number in numbers:
            for version in (4, 6):
                allowed = []
                for action, transports, (first, last), network in ordered:
                    if transport not in transports or not first <= number <= last or network.version != version:
                        continue
                    if action == 'deny':
                        if network.prefixlen == 0:
                            break
                        continue
                    allowed.append(network)
                    if _covers_everything(allowed, version):
                        open_ports.append(f'{transport} {number} from {ANYWHERE[version]}')
                        break
    return {'remote_admin_ingress_status': 'open' if open_ports else 'closed', 'remote_admin_open_ports': open_ports}


# --- Logging ---

def _useful_flow_log(log):
    return log.get('flow_log_status') == 'ACTIVE' and log.get('traffic_type') in ('ALL', 'REJECT')


def vpc_flow_log_status(vpc, flow_logs, account_id=None):
    """active, delivery_failed, missing or unknown, for logs that record rejected traffic."""
    if vpc.get('flow_logs_inventory_status') != 'complete' or not isinstance(flow_logs, dict):
        return 'unknown'
    logs = {}
    for log in _values(flow_logs):
        if _useful_flow_log(log):
            logs.setdefault(log.get('resource_id'), []).append(log.get('deliver_logs_status') != 'FAILED')
    subnets = vpc.get('subnets') or {}
    # Logs on every existing subnet record the same traffic as one on the VPC.
    if any(logs.get(vpc.get('id'), ())) or subnets and all(any(logs.get(subnet, ())) for subnet in subnets):
        return 'active'
    if account_id and vpc.get('owner_id') not in (None, account_id):
        return 'unknown'  # A shared VPC: its owner's flow logs are not visible to this account.
    return 'delivery_failed' if vpc.get('id') in logs else 'missing'


def bucket_object_logging(bucket, regions, kind):
    """(status, trails) for object-level CloudTrail events. kind is "read" or "write"."""
    # The stored bucket ARN is "arn:aws:s3:::name/*".
    service, _, rest = str(bucket.get('arn')).partition(':::')
    region = regions.get(bucket.get('region'))
    if not rest or not region or region.get('trails_inventory_status') != 'complete':
        return 'unknown', []
    prefix = f"{service}:::{bucket.get('name')}/"
    logged, partial, unknown = [], [], False
    for key, trail in (region.get('trails') or {}).items():
        # Another Region's trail is listed here as a stub that only names its home Region.
        if 'scout_link' in trail:
            trail = ((regions.get(trail.get('HomeRegion')) or {}).get('trails') or {}).get(key)
        if not isinstance(trail, dict) or trail.get('IsLogging') is None or trail.get(
                'selector_collection_status') != 'success':
            unknown = True
            continue
        if not trail['IsLogging']:
            continue
        coverage = {_basic_selector(row, prefix, kind) for row in trail.get('EventSelectors') or []}
        coverage |= {_advanced_selector(row, prefix, kind) for row in trail.get('AdvancedEventSelectors') or []}
        if 'full' in coverage:
            logged.append(trail.get('arn') or key)
        elif 'partial' in coverage:
            partial.append(trail.get('arn') or key)
    if logged:
        return 'logged', sorted(logged)
    return ('unknown' if unknown else 'partial' if partial else 'not_logged'), sorted(partial)


def _basic_selector(selector, prefix, kind):
    if selector.get('ReadWriteType', 'All') not in ('All', 'ReadOnly' if kind == 'read' else 'WriteOnly'):
        return 'none'
    values = [value for resource in selector.get('DataResources') or [] if resource.get('Type') == S3_OBJECT
              for value in resource.get('Values') or []]
    # "arn:aws:s3" selects every bucket; "arn:aws:s3:::name/" one bucket; a longer value some objects.
    service = prefix.partition(':::')[0]
    if any(value in (service, service + ':::', prefix) for value in values):
        return 'full'
    return 'partial' if any(value.startswith(prefix) for value in values) else 'none'


def _advanced_selector(selector, prefix, kind):
    result = 'full'
    fields = {row.get('Field'): row for row in selector.get('FieldSelectors') or []}
    if (fields.pop('eventCategory', {}).get('Equals') != ['Data']
            or S3_OBJECT not in (fields.pop('resources.type', {}).get('Equals') or [])):
        return 'none'
    read_only = fields.pop('readOnly', None)
    if read_only and ('true' if kind == 'read' else 'false') not in (read_only.get('Equals') or []):
        return 'none'
    for operator, values in fields.pop('resources.ARN', {}).items():
        if operator == 'Field' or not values:
            continue
        if operator == 'StartsWith':
            if any(prefix.startswith(value) for value in values):
                continue
            if not any(value.startswith(prefix) for value in values):
                return 'none'
        elif operator == 'NotStartsWith':
            if any(prefix.startswith(value) for value in values):
                return 'none'
            if not any(value.startswith(prefix) for value in values):
                continue
        result = 'partial'
    # Any other field, such as eventName or userIdentity.arn, leaves some events out.
    return 'partial' if fields else result


# --- Identity ---

def _policies_complete(iam):
    inventory = iam.get('identity_inventory')
    return isinstance(inventory, dict) and (inventory.get('components') or {}).get('policies') == 'complete'


def support_access(iam):
    """Whether AWSSupportAccess is attached. Only attached policies are collected."""
    record = {'id': 'support', 'name': 'AWS Support access', 'support_access_status': 'unknown', 'attached_to': {}}
    for policy in _values(iam.get('policies')):
        if str(policy.get('arn')).endswith(':iam::aws:policy/AWSSupportAccess') and policy.get('attached_to'):
            record.update(support_access_status='attached', attached_to={
                kind: [entity.get('name') for entity in entities] for kind, entities in policy['attached_to'].items()})
            return record
    if _policies_complete(iam):
        record['support_access_status'] = 'not_attached'
    return record


def external_analyzer_status(region):
    if region.get('analyzer_census_status') != 'complete':
        return 'unknown'
    analyzers = _values(region.get('analyzers'))
    if any(row.get('status') == 'ACTIVE' and row.get('type') in ('ACCOUNT', 'ORGANIZATION') for row in analyzers):
        return 'active'
    # A Region without any analyzer has its own rule, accessanalyzer-not-configured.
    return 'missing' if analyzers else 'not_configured'
