'use strict'
/* Saved evidence and rule text. The reference links require validated HTTPS addresses. */
globalThis.Piarun ??= {}
{
    const {list, own, record, text} = Piarun.findingData
    const make = (...arguments_) => Piarun.element(...arguments_)

    const LABELS = {
        resource_id: 'Resource ID', resource_arn: 'Resource ARN', account_id: 'Account ID', owner_id: 'Owner ID',
        reason_codes: 'Reason codes', evidence_quality: 'Evidence quality', resource_path: 'Resource path',
        confirmed_required_conditions: 'Confirmed required conditions', severity_assigned: 'Assigned severity',
        zero_findings_interpretation: 'Interpretation of zero flagged items',
    }

    function label(name) {
        const words = name.replaceAll('_', ' ')
        return Object.hasOwn(LABELS, name) ? LABELS[name] : words.charAt(0).toUpperCase() + words.slice(1)
    }

    function valueOf(value) {
        if (value !== null && typeof value === 'object' && Object.keys(value).length) {
            return make('pre', {class: 'finding-saved-value'}, JSON.stringify(value, null, 2))
        }
        return Piarun.shownValue(value)
    }

    function fieldList(data, promoted = []) {
        if (!record(data)) return valueOf(data)
        const names = new Set([...promoted.filter(name => Object.hasOwn(data, name)), ...Object.keys(data)])
        if (!names.size) return valueOf(data)
        const fields = make('dl', {class: 'finding-fields'})
        for (const name of names) {
            fields.append(make('dt', {}, label(name)), make('dd', {}, valueOf(data[name])))
        }
        return fields
    }

    function safeReference(value) {
        if (!text(value) || !/^https:\/\//i.test(value) || /[\s\u0000-\u001f\u007f\\]/.test(value)) return null
        try {
            const url = new URL(value)
            return url.protocol === 'https:' && url.hostname && !url.username && !url.password ? url.href : null
        } catch {
            return null
        }
    }

    function reference(value) {
        const target = record(value) ? own(value, 'url') ?? own(value, 'href') ?? own(value, 'link') : value
        const href = safeReference(target)
        const title = own(value, 'label') ?? own(value, 'title') ?? target
        return make('li', {}, href ? make('a', {href}, typeof title === 'string' ? title : target) : null,
            !href || record(value) ? valueOf(value) : null)
    }

    function references(value) {
        if (!Array.isArray(value) || value.length === 0) return valueOf(value)
        const items = make('ul', {})
        for (const entry of value) items.append(reference(entry))
        return items
    }

    const section = (title, body, className = '') => make('section', {class: `finding-section ${className}`},
        make('h2', {}, title), body)

    const titles = {flagged: 'Flagged', incomplete: 'Incomplete', review: 'Review', excepted: 'Excepted', secure: 'Secure',
        not_applicable: 'Not applicable', unknown: 'Unknown', unverified: 'Unverified', insecure: 'Insecure'}
    const statusName = value => Object.hasOwn(titles, value) ? titles[value] : label(String(value))
    const badge = value => make('span', {class: 'finding-status badge', 'data-status': value}, statusName(value))

    function evidenceCard(card) {
        const primary = ['resource_name', 'resource_id', 'resource_arn', 'resource_path', 'account_id', 'owner_id', 'severity',
            'confidence', 'evidence_quality', 'collection', 'reachability', 'claim_type', 'verification_status',
            'confirmed_required_conditions', 'required_conditions', 'supporting_evidence', 'technical_attributes', 'reason_codes']
        return make('section', {class: 'finding-evidence-card'}, make('h4', {}, 'Evidence card'), fieldList(card, primary))
    }

    function itemEvidence(row) {
        const part = make('div', {class: 'finding-item-evidence'})
        if (row.observations.length === 0 && row.cards.length === 0) {
            part.append(make('p', {}, Piarun.note('No evidence was saved for this item.')))
        }
        for (const data of row.observations) part.append(make('section', {}, make('h4', {}, 'Evidence'), fieldList(data,
            ['resource_identity', 'scope', 'outcome', 'evidence_policy', 'observed_attributes', 'supporting_evidence', 'reason_codes'])))
        for (const card of row.cards) part.append(evidenceCard(card))
        return part
    }

    const subset = (data, names) => Object.fromEntries(names.filter(name => Object.hasOwn(data, name)).map(name => [name, data[name]]))

    const RULE_GROUPS = [
        ['Policy and compliance', ['policy_requirement', 'policy_profile', 'policy_threshold', 'compliance']],
        ['Confidence and verification', ['confidence_assessment', 'confidence', 'verification_status', 'reason_codes']],
        ['Exceptions', ['exceptions', 'uncertain_exceptions', 'exception_fingerprints', 'fingerprints', 'exception_status']],
        ['Relationships and attack path candidates', ['relationships', 'relationship_graph', 'attack_paths', 'attack_path_candidates']],
    ]
    const NOTES = ['rationale', 'remediation', 'references']
    const HANDLED = new Set(['description', 'flagged_items', 'checked_items', 'items', 'excepted_items', 'undetermined_items',
        'evaluation_summary', 'finding_cards', ...NOTES, ...RULE_GROUPS.flatMap(([, names]) => names)])

    function ruleFacts(model) {
        const {data} = model
        if (!record(data)) return [section('Saved finding data', valueOf(data))]
        const shown = NOTES.filter(name => Object.hasOwn(data, name)).map(name => section(label(name),
            name === 'references' ? references(data[name]) : valueOf(data[name])))
        for (const [title, names] of RULE_GROUPS) {
            const values = subset(data, names)
            if (Object.keys(values).length) shown.push(section(title, fieldList(values)))
        }
        const extra = Object.fromEntries(Object.entries(data).filter(([name]) => includeProperty(name, data)))
        if (Object.keys(extra).length) shown.push(section('Saved finding properties', fieldList(extra)))
        return shown
    }

    function includeProperty(name, data) {
        if (name === 'item_keys') {
            return !Array.isArray(data.item_keys) || !Array.isArray(data.items) ||
                data.item_keys.length !== data.items.length || data.item_keys.length === 0
        }
        return !HANDLED.has(name)
    }

    function evaluationFacts(model) {
        const evaluation = own(model.data, 'evaluation_summary')
        const block = make('div', {}, fieldList({checked_items: own(model.data, 'checked_items'),
            flagged_items: own(model.data, 'flagged_items')}))
        if (record(evaluation)) {
            const properties = Object.fromEntries(Object.entries(evaluation).filter(([key]) => key !== 'observations' && key !== 'counts'))
            block.append(make('h3', {}, 'Outcome counts'), fieldList(evaluation.counts, ['secure', 'insecure', 'unknown', 'not_applicable']))
            if (Object.keys(properties).length) block.append(fieldList(properties))
        } else if (evaluation !== undefined) {
            block.append(valueOf(evaluation))
        }
        return section('Assessment counts', block)
    }

    function collectionFacts(model) {
        const {gaps, coverage, collection, collectionStatus} = model
        const hasStatus = Object.values(collectionStatus).some(value => value !== undefined)
        if (!gaps.length && !coverage.length && collection === undefined && !hasStatus) return null
        const part = make('details', {}, make('summary', {}, 'Recorded collection status'))
        if (hasStatus) part.append(fieldList(collectionStatus))
        if (collection !== undefined) part.append(fieldList(collection))
        for (const issue of list(gaps)) part.append(make('h3', {}, 'Collection issue'), fieldList(issue))
        for (const row of list(coverage)) part.append(make('h3', {}, 'Coverage'), fieldList(row))
        if (gaps.length || !model.complete) part.open = true
        return section('Collection', part)
    }

    function projectedField(field, results) {
        if (field.kind === 'scan' && Piarun.valueAt(results, field.path) === undefined) return null
        if (!Array.isArray(field.fields)) return field
        const fields = projectedFields(field.fields, results)
        if (fields === field.fields) return field
        return fields.length || field.parts ? {...field, fields} : null
    }

    function projectedFields(fields, results) {
        const view = fields.map(field => projectedField(field, results))
        return view.every((field, index) => field === fields[index]) ? fields : view.filter(Boolean)
    }

    function summarySection(part, resource, results) {
        if (part.kind === 'holders' && !Piarun.isEmpty(Piarun.valueAt(resource.fields, part.path)) &&
            [part.type, part.policies].some(path => Piarun.valueAt(results, path) === undefined)) return null
        if (!Array.isArray(part.fields)) return part
        const fields = projectedFields(part.fields, results)
        if (fields === part.fields) return part
        return part.kind === 'fields' && !fields.length ? null : {...part, fields}
    }

    function resourceContext(declaration, resource, {stored, results}) {
        if (stored !== 'db') return {declaration, partial: false}
        const sections = declaration.sections.map(part => summarySection(part, resource, results))
        const partial = sections.some((part, index) => part !== declaration.sections[index])
        return {declaration: {...declaration, sections: sections.filter(Boolean)}, partial}
    }

    Object.assign(Piarun.findingData, {badge, collectionFacts, evaluationFacts, evidenceCard, fieldList, itemEvidence,
        label, make, resourceContext, ruleFacts, section, statusName, valueOf})
}
