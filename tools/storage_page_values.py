"""Values and scripts for tools/storage_page_checks.py: what the synthetic account of the tests does not have."""
BUCKETS, TABLES = 'services.s3.buckets', 'services.dynamodb.regions.id.tables'
INSTANCES, SNAPSHOTS = 'services.rds.regions.id.vpcs.id.instances', 'services.rds.regions.id.vpcs.id.snapshots'
PARAMETERS, CLUSTERS = 'services.rds.regions.id.parameter_groups', 'services.redshift.regions.id.vpcs.id.clusters'
# Collectors store these only in some accounts, and the synthetic one is not among them. The first bucket gets them here.
RICH = """() => {
    const {iam, s3} = runResults.services, policies = Object.keys(iam.policies)
    const secure = {Bool: {'aws:SecureTransport': 'true'}}
    const held = kind => {
        const [holder, {inline_policies: inline = {}}] = Object.entries(iam[kind])[0]
        return {[holder]: {policies: {[policies[0]]: {condition: null}, [policies[1]]: {condition: secure}},
            inline_policies: {[Object.keys(inline)[0]]: {condition: null}}},
        'holder-gone': {policies: {'policy-gone': {condition: null}}}}
    }
    const edge = {id: 'edge-1', source: 'source-1', target: 'target-1', type: 'type-1', action: 'action-1',
        verification: 'POTENTIAL', confidence: 'MEDIUM', basis: 'basis-1',
        effective_permission_verified: false, execution_verified: false}
    const [name, bucket] = Object.entries(s3.buckets)[0]
    Object.assign(bucket, {groups: held('groups'), roles: held('roles'), users: held('users'), iam_policies_unread: 2,
        p5d_attack_path_details: [edge], p5d_attack_path_details_truncated: true,
        log_delivery_destinations: ['destination-1', 'destination-2'],
        object_write_logging_trails: ['trail-1'], object_read_logging_trails: ['trail-2']})
    Object.assign(bucket.m10q_backup, {selected_plan_ids: ['plan-1'], cross_region_evidence_regions: ['us-east-1'],
        operational_rpo: {state: 'met', latest_available_point_at: '2027-01-01', age_minutes: 5},
        restore_test_jobs_observed: [{restore_job_id: 'job-1', status: 'COMPLETED', validation_status: 'SUCCESSFUL'}]})
    return ['services', 's3', 'buckets', name]
}"""
RICH_LINES = (
    'Access logs through CloudWatch Logs: none destination-1, destination-2', 'write logging: unknown trail-1',
    'read logging: unknown trail-2', 'Incomplete: 2 IAM policies could not be read.',
    'Explicitly selected backup plan: plan-1',
    'Recovery evidence in other Region: us-east-1', 'Restore test: job-1; status: COMPLETED; validation: SUCCESSFUL',
    'Operational RPO state: met; latest point: 2027-01-01; age (minutes): 5',
    'type-1 — POTENTIAL (confidence MEDIUM) Source: source-1',
    'Edge: edge-1; effective authorization verified: false; execution verified: false', 'Partial detail display',
    'Bucket census: complete',
    'GroupName-11 PolicyName-12 true', 'RoleName-11 PolicyName-11 false', 'UserName-11 PolicyName-12 true',
    'holder-gone policy-gone false')
# A collector writes these if AWS refuses a question. {type: (fields to change, lines that the page must have)}
REFUSED = {
    BUCKETS: ({
        'versioning_status_enabled': None, 'web_hosting_enabled': '(gone)', 'public_access_block_configuration': None,
        'policy': '(gone)', 'policy_collection_status': 'failed', 'grantees': {}, 'acl_collection_status': 'failed',
        'encryption_evidence': 'unverified',
        'default_encryption_key': None}, (
        'Versioning: Not read', 'Static Website Hosting: Not read', 'Ignore Public ACLs: Not read',
        'Restrict Public Buckets: Not read',
        'Bucket Policy Not read', 'Bucket ACLs Not read', 'Encryption Key: Not read')),
    TABLES: ({
        'details_collection_status': 'failed', 'table_status': None, 'item_count': None, 'creation_date_time': None,
        'tags': None,
        'automatic_backups_enabled': None}, (
        'AWS did not return the details.', 'Status: Not read', 'Item Count: Not read', 'Creation Date: Not read',
        'Tags Not read',
        'Automatic Backups: Not read')),
    SNAPSHOTS: ({'attributes': {}, 'attributes_collection_status': 'failed'}, ('Attributes Not read',)),
    PARAMETERS: ({'parameters': {}}, ('Parameters Not read',)),
}
# The same fields if AWS has answered: nothing of it may look like a gap, and no two of them alike.
ANSWERED = {
    BUCKETS: ({
        'versioning_status_enabled': False, 'policy': '(gone)', 'policy_collection_status': 'absent', 'grantees': {},
        'default_encryption_key': None, 'logging': ''}, (
        'Versioning: Disabled', 'Bucket Policy Not in the results', 'Bucket ACLs (empty)', 'Encryption Key: None',
        'Logging: (empty)')),
    TABLES: ({'item_count': 0, 'tags': [], 'table_status': '(gone)'}, (
        'Item Count: 0', 'Tags (empty list)', 'Status: Not in the results')),
    INSTANCES: ({
        'BackupRetentionPeriod': 0, 'Endpoint': None, 'InstanceCreateTime': 'soon', 'DBInstanceStatus': 'backing-up',
        'MultiAZ': None}, (
        'Backup Retention Period: 0 days', 'Endpoint: Not in the results Publicly', 'Created: soon',
        'Status: Backing-up', 'Zones: Unknown')),
    CLUSTERS: ({'VpcSecurityGroups': [], 'Encrypted': False}, ('Encrypted: false', 'Security groups: (empty list)')),
}
WITH_CHANGES = """([names, changes]) => {
    const node = names.reduce((node, name) => node[name], runResults)
    for (const [name, value] of Object.entries(changes)) {
        if (value === '(gone)') delete node[name]
        else node[name] = value
    }
}"""
# Every text and every name of one resource becomes a hostile one, except those that the page needs to find it.
ALL_HOSTILE = """([names, text]) => {
    const change = (node, path) => {
        for (const [name, value] of Object.entries(node)) {
            if (value !== null && typeof value === 'object') change(value, [...path, name])
            else if (typeof value === 'string') node[name] = text
            else node[name] = Array.isArray(node) ? text : value
        }
        if (!Array.isArray(node) && path.length) node[text] = {[text]: [text, {[text]: text}]}
    }
    const node = names.reduce((node, name) => node[name], runResults)
    change(node, [])
    node[text] = [text]
}"""
# Each field of a resource gets values of other kinds. The page must say each of them, in its place or in "All fields".
MALFORMED = """async ([type, names]) => {
    const node = names.reduce((node, name) => node[name], runResults), lost = []
    const place = document.querySelector('#report-page')
    for (const [name, value] of Object.entries(node)) {
        for (const odd of ['Zq-odd', ['Zq-odd', null], {'Zq-odd': 1}, {a: 'Zq-odd'}, [[{b: 'Zq-odd'}]], [{c: 'Zq-odd'}, 5]]) {
            node[name] = odd
            place.replaceChildren()
            await Piarun.drawResources({type, path: names.join('.') === type ? type : [...names, 'view'].join('.')}, place, runResults)
            const parts = [...place.querySelectorAll('details')]
            await Promise.all(parts.map(part => new Promise(done => {
                part.addEventListener('toggle', done, {once: true})
                part.open = true
            })))
            const text = place.querySelector('.resource-details').textContent
            if (!text.includes('Zq-odd') || text.includes('[object Object]')) lost.push(`${name}: ${JSON.stringify(odd)}`)
        }
        node[name] = value
    }
    return lost
}"""
