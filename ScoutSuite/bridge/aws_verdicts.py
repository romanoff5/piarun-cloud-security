"""Verdicts from piarun that collectors and evidence share, without the AWS collectors: saved reports need no SDK."""
from piarun.model.classic_tls import classify_classic_elb_policy
from piarun.model.instance_metadata import classify_imds_v2

__all__ = ['classify_classic_elb_policy', 'classify_imds_v2']
