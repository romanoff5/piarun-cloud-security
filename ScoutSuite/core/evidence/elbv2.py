"""Evidence about Application Load Balancers and their listeners."""
POLICIES = {}
# The rule points at this value, and the classifier needs the object around it.
AROUND = {
    'alb-listener-tls-v1': 'SslPolicy',
}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'p3b-alb-backend-bypass-v1': 'POTENTIAL_NETWORK_EXPOSURE',
    'p3b-alb-hostname-cert-v1': 'VISIBLE_HOSTNAME_CORRELATION',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('backend_bypass_status', 'https_hostname_coverage_status', 'https_hostnames_checked',
         'https_hostname_mismatches')
