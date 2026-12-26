"""Evidence about policies of Classic Load Balancers."""
from ScoutSuite.bridge.aws_verdicts import classify_classic_elb_policy

POLICIES = {
    'classic-elb-tls-v1': classify_classic_elb_policy,
}
# The rule points at this value, and the classifier needs the object around it.
AROUND = {
    'classic-elb-tls-v1': 'reference_security_policy',
}
