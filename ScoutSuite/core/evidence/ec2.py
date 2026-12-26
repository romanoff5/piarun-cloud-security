"""Evidence about EC2: instances, security groups and settings of a Region."""
POLICIES = {}
# The rule points at this value, and the classifier needs the object around it.
AROUND = {
    'ec2-imds-v2-v1': 'imds_v2_status',
}
# What a finding claims. Other policies claim an observed configuration.
CLAIMS = {
    'ec2-direct-public-https-v1': 'POTENTIAL_NETWORK_EXPOSURE',
}
# Simple, non-secret attributes that a report may show. No other field gets into it.
FACTS = ('public_https_status', 'backend_bypass_status')
