"""Answers that the owner repaired with ticket 34 (E-85): X-83, X-104, X-105 and X-107.

X-84 is in optional_cases/network.py.
"""
import json

import pytest

from tests.contract.declared import evaluate, inventory_of, product_reader
from tests.fixtures import rules_folder


RULESET = json.loads((rules_folder('aws') / 'rulesets/default.json').read_text(encoding='utf-8'))['rules']
READER = product_reader('aws')[1]
OPEN_TO_ALL = ('ec2-security-group-opens-known-port-to-all', 'ec2-security-group-opens-plaintext-port',
               'ec2-security-group-opens-port-to-all', 'ec2-security-group-opens-all-ports-to-all')
# https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/registrar-tld-list.html and the page of each domain, 2026-12-30.
WITHOUT_LOCK = ('ch', 'cl', 'com.ar', 'au', 'com.au', 'net.au', 'de', 'es', 'eu', 'fi', 'it', 'jp', 'nl', 'nz', 'co.nz',
                'net.nz', 'org.nz', 'qa', 'ru', 'se')
WITH_LOCK = ('com', 'org', 'fr', 'co.za', 'co.uk', 'io', 'be', 'at', 'us', 'ca')


def outcomes(rules, data):
    """The outcomes of all items, by the ID of the rule, for the entries that the default ruleset has for these files."""
    entries = {f'{name}.json': [{**entry, 'enabled': True} for entry in RULESET[f'{name}.json']] for name in rules}
    results = evaluate(READER.read({'rules': entries}, 'synthetic'), inventory_of(data))
    return {rule: [item.outcome.value for item in result.items] for rule, result in results.items()}


def only(rule, data):
    (answers,) = outcomes([rule], data).values()
    return answers


def in_vpc(service, **resources):
    return {service: {'regions': {'eu-west-1': {'vpcs': {'vpc-1': resources}}}}}


def open_port(protocol, port):
    ports = {port: {'cidrs': [{'CIDR': '0.0.0.0/0'}]}}
    group = {'name': 'web', 'id': 'sg-1', 'rules': {
        'ingress': {'count': 1, 'protocols': {protocol: {'ports': ports}}}, 'egress': {'count': 0, 'protocols': {}}}}
    return in_vpc('ec2', security_groups={'sg-1': group})


def reporting(protocol, port):
    return sorted(rule for rule, answers in outcomes(OPEN_TO_ALL, open_port(protocol, port)).items() if 'insecure' in answers)


@pytest.mark.parametrize('port', ['21', '22', '23', '25', '1433', '1521', '2049', '3306', '3389', '5432', '27017'])
def test_a_tcp_port_with_a_rule_of_its_own_is_reported_once(port):
    (rule,) = reporting('TCP', port)
    assert rule != 'ec2-security-group-opens-TCP-port-to-all'


@pytest.mark.parametrize('port', ['21', '22', '23', '25', '1433', '1521', '2049', '3306', '3389', '5432', '27017', '161'])
def test_the_same_port_with_udp_is_reported_too(port):
    assert reporting('UDP', port) == ['ec2-security-group-opens-UDP-port-to-all']


@pytest.mark.parametrize('protocol, port, rules', [
    ('UDP', '53', ['ec2-security-group-opens-DNS-port-to-all']),
    ('TCP', '53', ['ec2-security-group-opens-TCP-port-to-all']),
    ('TCP', '8080', ['ec2-security-group-opens-TCP-port-to-all']),
    ('TCP', '80', []), ('TCP', '443', []), ('UDP', '443', []),
    ('TCP', '0-65535', ['ec2-security-group-opens-all-ports-to-all']),
    ('UDP', '1-65535', ['ec2-security-group-opens-all-ports-to-all']),
    ('ALL', '1-65535', ['ec2-security-group-opens-all-ports-to-all'])])
def test_other_ports(protocol, port, rules):
    assert reporting(protocol, port) == rules


def test_a_range_is_reported_as_a_whole_and_for_each_known_port_in_it():
    assert reporting('TCP', '22-24') == [
        'ec2-security-group-opens-SSH-port-to-all', 'ec2-security-group-opens-TCP-port-to-all',
        'ec2-security-group-opens-plaintext-port-Telnet']


@pytest.mark.parametrize('protocol, port, expected', [
    ('HTTP', 80, 'insecure'), ('HTTP', 443, 'insecure'), ('TCP', 80, 'insecure'), ('TCP', 8443, 'insecure'),
    ('TCP', 443, 'secure'), ('HTTPS', 443, 'secure'), ('HTTPS', 8443, 'secure'), ('SSL', 993, 'secure'),
    (None, 443, 'unknown'), ('TCP', None, 'unknown')])
def test_listener_of_a_classic_load_balancer(protocol, port, expected):
    listener = {'Protocol': protocol, 'LoadBalancerPort': port}
    data = in_vpc('elb', elbs={'elb-1': {'name': 'shop', 'listeners': {'listener': listener}}})
    assert only('elb-listener-allowing-cleartext', data) == [expected]


@pytest.mark.parametrize('name, expected', [
    *[(f'example.{ending}', 'insecure') for ending in WITHOUT_LOCK],
    *[(f'example.{ending}', 'secure') for ending in WITH_LOCK],
    ('shop.example.de', 'insecure'), ('example.code', 'secure'), ('examplede', 'secure'), ('de.example.com', 'secure'),
    (None, 'unknown')])
def test_domains_whose_top_level_domain_has_no_lock(name, expected):
    data = {'route53': {'regions': {'us-east-1': {'domains': {'domain': {'name': name}}}}}}
    assert only('route53-domain-transferlock-not-authorized', data) == [expected]


@pytest.mark.parametrize('kind, expected', [
    ('g3.4xlarge', 'insecure'), ('g3.8xlarge', 'insecure'), ('g3.16xlarge', 'insecure'), ('g3s.xlarge', 'secure'),
    ('g3.4', 'secure'), (None, 'unknown')])
def test_instance_type_of_a_list(kind, expected):
    data = in_vpc('ec2', instances={'i-1': {'name': 'worker', 'InstanceType': kind}})
    assert only('ec2-instance-types', data) == [expected]
