"""Synthetic reports for the finding preview and compatibility checkpoint."""
import contextlib
import copy
import json
import pickle
import sqlite3

from ScoutSuite.output.html import ScoutReport
from piarun.providers.aws.catalogue.menu import menu
from piarun.report.page import TARGET
from piarun.report.scan_files import Format, ScanFiles
from tools.appearance.data import RESULTS


REGION = 'eu-central-1'
QUEUE = f'sqs.regions.{REGION}.queues.fixture-queue'
TOPIC = f'sns.regions.{REGION}.topics.fixture-topic'
INSTANCE = f'ec2.regions.{REGION}.vpcs.vpc-fixture.instances.i-fixture'
BUCKET = 's3.buckets.fixture-bucket'
CENSUS = 'Fixture bucket census detail'
RULE = 'fixture-cross-resource'
FINDINGS = '#services.sqs.findings'
ITEMS = f'{FINDINGS}.{RULE}.items'
ITEM_KEY = 'k1:11111111111111111111111111111111'
FINGERPRINT = 'fixture-fingerprint-v1'
HOSTILE = '<img src="https://invalid.example/path" onerror="globalThis.findingInjected=true">'
EXCEPTIONS = {'sqs': {RULE: [INSTANCE]}}
GRAPH = {'status': 'unknown', 'nodes_count': 2, 'edges_count': 1, 'collection': {'iam': 'partial'},
         'limitations': ['Synthetic trust data was unavailable'],
         'nodes': [{'id': 'fixture-subject'}, {'id': 'fixture-target'}],
         'edges': [{'source': 'fixture-subject', 'target': 'fixture-target', 'type': 'observed relationship'}]}


def baseline_results():
    return json.loads(RESULTS.read_text(encoding='utf-8'))


def _finding(title, **changes):
    return {'description': title, 'path': 'sqs.regions.id.queues.id', 'dashboard_name': 'Resources',
            'service': 'sqs', 'level': 'danger', 'checked_items': 1, 'flagged_items': 0, 'items': [],
            'assessment_status': 'evaluated', **changes}


def _mixed_finding():
    counts = {'insecure': 2, 'secure': 2, 'unknown': 1, 'not_applicable': 1}
    observations = [
        {'resource_path': QUEUE, 'outcome': 'insecure', 'observed_attributes': {'encrypted': False, 'retention': 0}},
        {'resource_path': INSTANCE, 'outcome': 'insecure', 'reason_codes': ['PreviouslyExcepted']},
        {'resource_path': TOPIC, 'outcome': 'unknown', 'reason_codes': ['TopicAccessDenied']},
        {'resource_path': TOPIC + '.name', 'outcome': 'secure'},
        {'resource_path': QUEUE + '.optional', 'outcome': 'not_applicable'},
        {'resource_path': BUCKET, 'outcome': 'secure'},
    ]
    return _finding('Cross-resource encryption ' + HOSTILE, checked_items=6, flagged_items=1, items=[QUEUE],
                    item_keys=[ITEM_KEY], excepted_items=[INSTANCE], uncertain_exceptions=[INSTANCE],
                    fingerprint=FINGERPRINT, assessment_status='incomplete',
                    rationale='Synthetic encryption evidence was incomplete.', remediation='Verify the key configuration.',
                    references=['https://docs.example.invalid/control', 'javascript:globalThis.findingInjected=true'],
                    evaluation_summary={'counts': counts, 'observations': observations})


def _add_resources(results):
    queue = {'name': 'Fixture queue', 'kms_master_key_id': '', 'sqs_managed_sse_enabled': False,
             'message_retention_period': 0, 'details_collection_status': 'denied', 'unknown_setting': None}
    topic = {'name': 'Fixture topic', 'kms_master_key_id': None, 'subscriptions': {}}
    instance = {'name': 'Fixture instance', 'id': 'i-fixture'}
    services = {
        'sqs': {'regions': {REGION: {'queues': {'fixture-queue': queue}}}},
        'sns': {'regions': {REGION: {'topics': {'fixture-topic': topic}}}},
        'ec2': {'regions': {REGION: {'vpcs': {'vpc-fixture': {'instances': {'i-fixture': instance}}}}}},
        'iam': {'attack_paths_p5d': copy.deepcopy(GRAPH), 'relationship_graph': copy.deepcopy(GRAPH)},
        's3': {'buckets': {'fixture-bucket': {'name': 'Fixture bucket'}}, 'bucket_inventory_status': CENSUS},
    }
    for service in services.values():
        service.update(findings={}, filters={})
    results['services'].update(services)
    results['service_list'] = sorted(results['services'])
    results['metadata'] = {group: group_menu for group, definitions in menu().items()
                           if (group_menu := {service: definition for service, definition in definitions.items()
                                              if service in results['services'] or service == 'summaries'})}
    return services


def mixed_results():
    results = baseline_results()
    services = _add_resources(results)
    services['sqs']['findings'] = {
        RULE: _mixed_finding(),
        'fixture-secure': _finding('Verified queue ownership', evaluation_summary={'counts': {'secure': 1}}),
        'fixture-unknown': _finding('Unreadable attributes', assessment_status='incomplete',
                                    evaluation_summary={'counts': {'unknown': 1}}),
    }
    results['collection_status']['issues'].append(
        {'scope': 'sns', 'region': REGION, 'status': 'denied', 'reason_code': 'TopicAccessDenied'})
    return results


def budget_results(size):
    results = mixed_results()
    rows = {f'q-{i:06}': {'name': f'Synthetic queue {i}', 'message_retention_period': i} for i in range(size)}
    sqs = results['services']['sqs']
    sqs['regions'][REGION]['queues'] = rows
    items = [f'sqs.regions.{REGION}.queues.{name}' for name in list(rows)[::6]]
    sqs['findings'][RULE] = _finding('Cross-resource encryption', checked_items=size, flagged_items=len(items),
                                    items=items)
    return results


def _historical(files, results):
    earlier = {key: value for key, value in results.items() if key not in ('report_schema_version', 'collection_status')}
    if files.stored == Format.JAVASCRIPT:
        files.results.write_text('scoutsuite_results =\n' + json.dumps(earlier), encoding='utf-8')
        return
    with contextlib.closing(sqlite3.connect(files.results)) as conn, conn:
        conn.execute('DELETE FROM unnamed')
        conn.executemany('INSERT INTO unnamed VALUES (?, ?)',
                         [(key, pickle.dumps(value, protocol=4)) for key, value in earlier.items()])


def written(folder, results, *, stored=Format.JAVASCRIPT, former=False, historical=False):
    """Write a synthetic report. former: with the former pages for findings. Only test data is read or generated."""
    folder.mkdir(parents=True, exist_ok=True)
    files = ScanFiles(folder, 'findings', stored)
    result_format = 'sqlite' if stored == Format.SQLITE else 'json'
    ScoutReport('aws', report_name=files.name, report_dir=str(folder), result_format=result_format).save(
        results, EXCEPTIONS, force_write=True)
    if historical:
        _historical(files, results)
    if former:
        without_finding_pages(files.page)
    return files.page


def without_finding_pages(page):
    """The report has the former pages for findings again. Only a comparison needs them; no reader can choose them."""
    (page.parent / TARGET / 'js/finding_driver.js').write_text("'use strict'\n", encoding='utf-8')
