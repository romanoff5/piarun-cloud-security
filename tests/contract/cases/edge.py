"""ELB, ELBv2, Route 53 and CloudFront. The names are those of tests/contract/accounts/edge.py."""
from tests.contract.accounts import edge as account  # noqa: F401  Used by the test.
from tests.contract.rule_cases import Case


REFUSED = ('elb', 'elbv2', 'route53', 'route53domains', 'cloudfront')
ELB = 'https://docs.aws.amazon.com/elasticloadbalancing/latest/'
ALB, CLASSIC = ELB + 'application/', ELB + 'classic/'
DOMAINS = 'https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/'
CLOUDFRONT = 'https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/'


def case(rule, level, insecure, source, **more):
    return Case(rule, rule, level, insecure, source, **more)


CASES = [
    case('cloudfront-distribution-cleartext-origin', 'warning', {'EHTTP', 'EVIEWER'},
         CLOUDFRONT + 'using-https-cloudfront-to-custom-origin.html'),
    case('cloudfront-distribution-insecure-origin', 'warning', {'ETLS10', 'ETLS11', 'EDEFAULT'},
         CLOUDFRONT + 'secure-connections-supported-viewer-protocols-ciphers.html', missed={'ETLS11'}, differs='X-09'),
    case('cloudfront-distribution-insufficient-viewer-security', 'warning', {'EDEFAULT'},
         CLOUDFRONT + 'cnames-and-https-requirements.html'),
    case('elb-listener-allowing-cleartext', 'danger', {'clb-http', 'clb-tcp'}, CLASSIC + 'elb-listener-config.html'),
    case('elb-no-access-logs', 'warning', {'clb-nologs'}, CLASSIC + 'access-log-collection.html'),
    case('elb-older-ssl-policy', 'danger', {'tls-old', 'tls-shared'}, CLASSIC + 'elb-security-policy-table.html',
         missed={'tls-shared'}, differs='X-10'),
    case('elbv2-http-request-smuggling', 'danger', {'alb-headers'}, ALB + 'application-load-balancers.html'),
    case('elbv2-listener-allowing-cleartext', 'danger', {'alb-http', 'alb-redirect-http'},
         ALB + 'create-https-listener.html'),
    case('elbv2-no-access-logs', 'warning', {'alb-nologs', 'nlb-nologs'}, ALB + 'load-balancer-access-logs.html'),
    case('elbv2-no-deletion-protection', 'warning', {'alb-deletable'}, ALB + 'application-load-balancers.html'),
    case('elbv2-older-ssl-policy', 'warning', {'alb-old', 'nlb-old'}, ALB + 'describe-ssl-policies.html'),
    case('route53-domain-no-autorenew', 'danger', {'expiring.example.com'}, DOMAINS + 'domain-renew.html'),
    case('route53-domain-no-transferlock', 'danger', {'unlocked.example.com', 'example.de'}, DOMAINS + 'domain-lock.html'),
    case('route53-domain-transferlock-not-authorized', 'danger', {'example.de'}, DOMAINS + 'registrar-tld-list.html'),
]
