"""Errors of AWS APIs as the SDK raises them."""
from botocore.exceptions import ClientError


def error(code, status=400):
    return ClientError({'Error': {'Code': code, 'Message': 'synthetic'}, 'ResponseMetadata': {'HTTPStatusCode': status}},
                       'Operation')


def denied():
    return error('AccessDenied', 403)
