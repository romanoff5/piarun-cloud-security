"""Load balancers, domains and CloudFront: one careful account, and the same account with one resource for each mistake."""
from tests.contract.aws_account import ACCOUNT, days_ago


SERVICES = ('elb', 'elbv2', 'route53', 'cloudfront')
REGION = 'us-east-1'  # Route 53 answers questions about domains only here.
OPTIONS = {'regions': [REGION]}
GOOD_TLS, OLD_TLS = 'ELBSecurityPolicy-TLS13-1-2-2021-06', 'ELBSecurityPolicy-2016-08'
TO_HTTPS = {'Type': 'redirect', 'RedirectConfig': {'Protocol': 'HTTPS', 'Port': '443', 'StatusCode': 'HTTP_301'}}
TO_HTTP = {'Type': 'redirect', 'RedirectConfig': {'Protocol': 'HTTP', 'Port': '8080', 'StatusCode': 'HTTP_301'}}
FORWARD = {'Type': 'forward', 'TargetGroupArn': f'arn:aws:elasticloadbalancing:{REGION}:{ACCOUNT}:targetgroup/t/1'}
TAGS = [{'Key': 'purpose', 'Value': 'synthetic'}]
PROTECTED = {'access_logs.s3.enabled': 'true', 'deletion_protection.enabled': 'true',
             'routing.http.drop_invalid_header_fields.enabled': 'true'}

# Classic load balancers. policy: (name, are old protocols allowed, or the predefined policy that it refers to)
GOOD_CLASSIC = {'clb-good': {'listener': ('HTTPS', 443), 'logs': True, 'policy': ('tls-shared', False)},
                'clb-predefined': {'listener': ('SSL', 443), 'logs': True,
                                   'policy': ('tls-predefined', 'ELBSecurityPolicy-TLS-1-2-2017-01')},
                'clb-ssl': {'listener': ('SSL', 8443), 'logs': True}}
BAD_CLASSIC = {'clb-http': {'listener': ('HTTP', 80), 'logs': True}, 'clb-tcp': {'listener': ('TCP', 8080), 'logs': True},
               'clb-nologs': {'listener': ('HTTPS', 443), 'logs': False},
               'clb-old': {'listener': ('HTTPS', 443), 'logs': True, 'policy': ('tls-old', True)},
               'clb-samename': {'listener': ('HTTPS', 443), 'logs': True, 'policy': ('tls-shared', True)},
               'clb-default': {'listener': ('HTTPS', 443), 'logs': True, 'policy': ('tls-default', OLD_TLS)}}

# Application and network load balancers. listener: (protocol, port, action, TLS policy)
GOOD_MODERN = {
    'alb-good': {'listener': ('HTTPS', 443, FORWARD, GOOD_TLS)}, 'alb-redirect': {'listener': ('HTTP', 80, TO_HTTPS, None)},
    'nlb-good': {'type': 'network', 'listener': ('TLS', 443, FORWARD, GOOD_TLS)},
    'nlb-tcp': {'type': 'network', 'listener': ('TCP', 443, FORWARD, None), 'change': {'access_logs.s3.enabled': 'false'}}}
BAD_MODERN = {
    'alb-http': {'listener': ('HTTP', 80, FORWARD, None)}, 'alb-redirect-http': {'listener': ('HTTP', 80, TO_HTTP, None)},
    'alb-nologs': {'listener': ('HTTPS', 443, FORWARD, GOOD_TLS), 'change': {'access_logs.s3.enabled': 'false'}},
    'nlb-nologs': {'type': 'network', 'listener': ('TLS', 443, FORWARD, GOOD_TLS),
                   'change': {'access_logs.s3.enabled': 'false'}},
    'alb-deletable': {'listener': ('HTTPS', 443, FORWARD, GOOD_TLS), 'change': {'deletion_protection.enabled': 'false'}},
    'alb-headers': {'listener': ('HTTPS', 443, FORWARD, GOOD_TLS),
                    'change': {'routing.http.drop_invalid_header_fields.enabled': 'false'}},
    'alb-old': {'listener': ('HTTPS', 443, FORWARD, OLD_TLS)},
    'nlb-old': {'type': 'network', 'listener': ('TLS', 443, FORWARD, OLD_TLS)}}

GOOD_DOMAINS = {'example.com': {}}
BAD_DOMAINS = {'expiring.example.com': {'AutoRenew': False}, 'unlocked.example.com': {'TransferLock': False},
               'example.de': {'TransferLock': False}}  # .de has no transfer lock.

# Distributions: (protocol policy of the origin, certificate)
OWN_CERTIFICATE = {'ACMCertificateArn': f'arn:aws:acm:{REGION}:{ACCOUNT}:certificate/1', 'SSLSupportMethod': 'sni-only',
                   'CloudFrontDefaultCertificate': False}
MODERN = {**OWN_CERTIFICATE, 'MinimumProtocolVersion': 'TLSv1.2_2021'}
GOOD_DISTRIBUTIONS = {'EGOOD': ('https-only', MODERN), 'EBUCKET': (None, MODERN)}
BAD_DISTRIBUTIONS = {
    'EHTTP': ('http-only', MODERN), 'EVIEWER': ('match-viewer', MODERN),
    'ETLS10': ('https-only', {**OWN_CERTIFICATE, 'MinimumProtocolVersion': 'TLSv1'}),
    'ETLS11': ('https-only', {**OWN_CERTIFICATE, 'MinimumProtocolVersion': 'TLSv1.1_2016'}),
    'EDEFAULT': ('https-only', {'CloudFrontDefaultCertificate': True, 'MinimumProtocolVersion': 'TLSv1',
                                'CertificateSource': 'cloudfront'})}


def _classic_answers(balancers):
    def listing(_):
        return {'LoadBalancerDescriptions': [{
            'LoadBalancerName': name, 'DNSName': name + '.example.com', 'VPCId': 'vpc-1', 'Scheme': 'internal', 'Subnets': [],
            'SecurityGroups': [], 'Instances': [], 'AvailabilityZones': [REGION + 'a'], 'CreatedTime': days_ago(9),
            'ListenerDescriptions': [{
                'Listener': {'Protocol': data['listener'][0], 'LoadBalancerPort': data['listener'][1], 'InstancePort': 80},
                'PolicyNames': [data['policy'][0]] if 'policy' in data else []}]} for name, data in balancers.items()]}

    def policies(request):
        name, old = balancers[request['LoadBalancerName']]['policy']
        protocols = {'Protocol-TLSv1': old, 'Protocol-TLSv1.1': old, 'Protocol-SSLv3': False, 'Protocol-TLSv1.2': True}
        if isinstance(old, str):
            protocols = {'Reference-Security-Policy': old}
        return {'PolicyDescriptions': [{
            'PolicyName': name, 'PolicyTypeName': 'SSLNegotiationPolicyType', 'PolicyAttributeDescriptions': [
                {'AttributeName': key, 'AttributeValue': value if isinstance(value, str) else str(value).lower()}
                for key, value in protocols.items()]}]}

    return {'elb:DescribeLoadBalancers': listing, 'elb:DescribeLoadBalancerPolicies': policies,
            'elb:DescribeTags': lambda request: {'TagDescriptions': [
                {'LoadBalancerName': name, 'Tags': TAGS} for name in request['LoadBalancerNames']]},
            'elb:DescribeLoadBalancerAttributes': lambda request: {'LoadBalancerAttributes': {
                'AccessLog': {'Enabled': balancers[request['LoadBalancerName']]['logs']}}}}


def classic_account(balancers):
    return _classic_answers(balancers)


def _modern_answers(balancers):
    arns = {f'arn:aws:elasticloadbalancing:{REGION}:{ACCOUNT}:loadbalancer/{data.get("type", "application")[:3]}/{name}/1':
            (name, data) for name, data in balancers.items()}

    def listeners(request):
        arn = request['LoadBalancerArn']
        protocol, port, action, policy = arns[arn][1]['listener']
        listener = {'ListenerArn': arn + '/listener', 'LoadBalancerArn': arn, 'Protocol': protocol, 'Port': port,
                    'DefaultActions': [action]}
        return {'Listeners': [{**listener, 'SslPolicy': policy} if policy else listener]}

    def attributes(request):
        data = arns[request['LoadBalancerArn']][1]
        values = {**PROTECTED, **data.get('change', {})}
        if data.get('type') == 'network':
            values.pop('routing.http.drop_invalid_header_fields.enabled')
        return {'Attributes': [{'Key': key, 'Value': value} for key, value in values.items()]}

    listing = [{'LoadBalancerArn': arn, 'LoadBalancerName': name, 'Type': data.get('type', 'application'),
                'DNSName': name + '.example.com', 'Scheme': 'internal', 'VpcId': 'vpc-1',
                'State': {'Code': 'active'}, 'SecurityGroups': []}
               for arn, (name, data) in arns.items()]
    return {'elbv2:DescribeLoadBalancers': {'LoadBalancers': listing}, 'elbv2:DescribeListeners': listeners,
            'elbv2:DescribeLoadBalancerAttributes': attributes,
            'elbv2:DescribeTags': lambda request: {'TagDescriptions': [
                {'ResourceArn': arn, 'Tags': TAGS} for arn in request['ResourceArns']]}}


def _distribution(name, origin_policy, certificate):
    origin = {'Id': 'o', 'DomainName': 'origin.example.com'}
    origin.update({'CustomOriginConfig': {'HTTPPort': 80, 'HTTPSPort': 443, 'OriginProtocolPolicy': origin_policy}}
                  if origin_policy else {'S3OriginConfig': {'OriginAccessIdentity': ''}})
    empty = {'Quantity': 0}
    return {'Id': name, 'ARN': f'arn:aws:cloudfront::{ACCOUNT}:distribution/{name}', 'Status': 'Deployed',
            'LastModifiedTime': days_ago(9), 'DomainName': name.lower() + '.cloudfront.net', 'Aliases': empty,
            'Origins': {'Quantity': 1, 'Items': [origin]}, 'CacheBehaviors': empty, 'CustomErrorResponses': empty,
            'DefaultCacheBehavior': {'TargetOriginId': 'o', 'ViewerProtocolPolicy': 'https-only'}, 'Comment': '',
            'PriceClass': 'PriceClass_All', 'Enabled': True, 'ViewerCertificate': certificate, 'WebACLId': '',
            'Restrictions': {'GeoRestriction': {'RestrictionType': 'none', **empty}}, 'HttpVersion': 'http2',
            'IsIPV6Enabled': True, 'Staging': False}


def _account(classic, modern, domains, distributions):
    vpc = {'VpcId': 'vpc-1', 'State': 'available', 'CidrBlock': '10.0.0.0/16', 'IsDefault': False, 'OwnerId': ACCOUNT}
    return {**_classic_answers(classic), **_modern_answers(modern),
            'ec2:DescribeRegions': {'Regions': []}, 'ec2:DescribeVpcs': {'Vpcs': [vpc]},
            'route53domains:ListDomains': {'Domains': [
                {'DomainName': name, 'AutoRenew': True, 'TransferLock': True, **change} for name, change in domains.items()]},
            'cloudfront:ListDistributions': {'DistributionList': {
                'Marker': '', 'MaxItems': 100, 'IsTruncated': False, 'Quantity': len(distributions),
                'Items': [_distribution(name, *data) for name, data in distributions.items()]}}}


def good():
    return _account(GOOD_CLASSIC, GOOD_MODERN, GOOD_DOMAINS, GOOD_DISTRIBUTIONS)


def bad():
    return _account({**GOOD_CLASSIC, **BAD_CLASSIC}, {**GOOD_MODERN, **BAD_MODERN}, {**GOOD_DOMAINS, **BAD_DOMAINS},
                    {**GOOD_DISTRIBUTIONS, **BAD_DISTRIBUTIONS})
