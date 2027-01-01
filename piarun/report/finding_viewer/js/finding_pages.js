'use strict'
/* Finding lists and checked items. Search and filters use the data of the open page. */
globalThis.Piarun ??= {}
{
    const data = Piarun.findingData
    const {badge, itemEvidence, label, make, own, record, statusName, text, valueOf, word} = data
    const statuses = ['flagged', 'incomplete', 'review', 'excepted', 'secure', 'not_applicable', 'unverified']
    const kinds = ['insecure', 'flagged', 'excepted', 'review', 'secure', 'unknown', 'not_applicable', 'unverified']

    function findingHref(path) {
        try {
            return Piarun.addressOf(path.split('.'))
        } catch {
            return null
        }
    }

    function findingLink(path, children) {
        const href = findingHref(path)
        return href ? make('a', {href}, children) : make('span', {}, children)
    }

    function filterControl(box, filters, {key, title, choices}, redraw) {
        const search = choices === null
        const control = search ? make('input', {type: 'search'}) : make('select')
        for (const [value, name] of choices ?? []) {
            const option = make('option', {}, name)
            option.value = value
            control.append(option)
        }
        control.value = filters[key] ?? ''
        control.addEventListener(search ? 'input' : 'change', () => {
            filters[key] = control.value
            redraw()
        })
        box.append(make('label', {class: search ? 'list-search' : ''}, title, control))
    }

    const choices = (all, values) => [['', all], ...values.map(value => [value, statusName(value)])]

    function findingsTable(list, base) {
        const table = make('table', {}, make('thead', {}, make('tr', {}, ['Finding', 'Status', 'Severity', 'Flagged items',
            'Checked items'].map(name => make('th', {scope: 'col'}, name)))))
        const rows = make('tbody')
        for (const model of list) {
            const name = findingLink(`${base}.${model.rule}.items`, text(model.title) ? model.title : model.rule)
            rows.append(make('tr', {}, make('th', {scope: 'row', class: 'finding-name'}, name), make('td', {}, badge(model.status),
                model.status !== 'flagged' && model.flagged ? badge('flagged') : null), make('td', {}, valueOf(model.severity)),
            make('td', {}, valueOf(own(model.data, 'flagged_items'))), make('td', {}, valueOf(own(model.data, 'checked_items')))))
        }
        table.append(rows)
        return table
    }

    function graphLinks(service) {
        if (service !== 'iam') return null
        return make('p', {class: 'finding-related'}, findingLink('services.iam.relationship_graph', 'Saved relationships'),
            findingLink('services.iam.attack_paths_p5d', 'Saved attack path candidates'))
    }

    function drawList(root, models, {base, results, service, filters}) {
        const saved = own(own(own(results, 'services'), service), 'findings')
        const toolbar = make('div', {class: 'finding-toolbar'}), list = make('div', {class: 'finding-list'})
        const levels = [...new Set(['good', 'warning', 'review', 'danger', ...models.map(model => word(model.severity))])].filter(Boolean)
        function redraw() {
            const matches = Piarun.filterFindings(models, filters)
            const message = record(saved) ? 'No findings match these filters.' : 'Findings are unavailable in the results.'
            list.replaceChildren(matches.length ? findingsTable(matches, base) : make('p', {class: 'finding-empty'},
                models.length || !record(saved) ? message : 'No findings were saved for this service.', !record(saved) ? valueOf(saved) : null))
        }
        filterControl(toolbar, filters, {key: 'query', title: 'Search findings', choices: null}, redraw)
        filterControl(toolbar, filters, {key: 'status', title: 'Finding status', choices: choices('All statuses', statuses)}, redraw)
        filterControl(toolbar, filters, {key: 'severity', title: 'Severity', choices: choices('All severities', levels)}, redraw)
        root.append(make('h2', {}, 'Findings'), graphLinks(service) ?? '', toolbar, list)
        redraw()
    }

    function itemHeader(row) {
        return make('div', {class: 'finding-item-header'},
            make('h4', {}, text(row.path) ? make('samp', {}, row.path) : 'Checked item'), badge(row.kind),
            row.outcome === 'insecure' ? make('span', {}, 'Insecure outcome') : null,
            row.key === undefined ? null : make('span', {class: 'finding-item-key'}, 'Item key ', valueOf(row.key)))
    }

    function checkedItem(row, match, context) {
        return make('article', {class: 'finding-checked-item'}, itemHeader(row),
            row.value === undefined || row.value === row.path ? null : make('div', {}, 'Saved item ', valueOf(row.value)),
            itemEvidence(row), data.itemResource(match, context))
    }

    function visibleItem({row}, filters) {
        const query = String(filters.query ?? '').trim().toLowerCase()
        return (!filters.outcome || row.kind === filters.outcome || row.outcome === filters.outcome) &&
            (!query || data.searchText(row.path, row.key, row.value, row.observations, row.cards).includes(query))
    }

    function showItems(groups, {results, stored, filters}) {
        const result = document.createDocumentFragment()
        for (const [type, group] of groups) {
            const items = group.filter(entry => visibleItem(entry, filters))
            if (!items.length) continue
            const part = make('section', {class: 'finding-resource-group'},
                make('h3', {}, type ? make('samp', {}, type) : 'Other checked items'))
            for (const {row, match} of items) part.append(checkedItem(row, match, {results, stored}))
            result.append(part)
        }
        return result
    }

    async function drawItems(root, model, {results, stored, filters}) {
        const toolbar = make('div', {class: 'finding-toolbar'}), list = make('div')
        root.append(make('section', {class: 'finding-section'}, make('h2', {}, 'Checked items'), toolbar, list))
        if (!model.rows.length) {
            list.append(make('p', {}, Piarun.note('No individual checked items were saved.')))
            return
        }
        list.append(make('p', {}, 'Reading resource details…'))
        const groups = await data.findingResourceGroups(model.rows, results, stored)
        function redraw() {
            const items = showItems(groups, {results, stored, filters})
            list.replaceChildren(items.childNodes.length ? items : make('p', {class: 'finding-empty'}, 'No checked items match these filters.'))
        }
        filterControl(toolbar, filters, {key: 'query', title: 'Search checked items', choices: null}, redraw)
        filterControl(toolbar, filters, {key: 'outcome', title: 'Item outcome', choices: choices('All outcomes', kinds)}, redraw)
        redraw()
    }

    async function drawDetails(root, model, page) {
        root.append(make('p', {class: 'finding-related'}, findingLink(page.base, 'Back to findings'), data.formerViewButton?.() ?? null))
        if (!model) {
            root.append(make('h2', {}, 'Finding is unavailable'))
            return
        }
        root.append(make('h2', {}, text(model.title) ? model.title : model.rule), make('p', {}, make('samp', {}, model.rule)),
            make('p', {class: 'finding-summary'}, badge(model.status), model.status !== 'flagged' && model.flagged ? badge('flagged') : null,
                label('severity'), ' ', valueOf(model.severity)), data.evaluationFacts(model))
        if (model.status === 'unverified') root.append(make('p', {}, Piarun.note('The saved results do not establish complete coverage.')))
        if (!text(model.title)) root.append(make('p', {}, 'Saved description ', valueOf(own(model.data, 'description'))))
        const collection = data.collectionFacts(model)
        if (collection) root.append(collection)
        for (const fact of data.ruleFacts(model)) root.append(fact)
        const links = graphLinks(page.service)
        if (links) root.append(links)
        if (model.cards.length) {
            const cards = make('div')
            for (const card of model.cards) cards.append(data.evidenceCard(card))
            root.append(data.section('Additional evidence cards', cards))
        }
        await drawItems(root, model, page)
    }

    async function drawFindingPage(path, element, results, stored, filters = {}) {
        const address = Piarun.findingAddress(path)
        if (!address) throw new Error('This address is not a finding page.')
        const {service, rule} = address, models = Piarun.findingModels(results, service), base = `services.${service}.findings`
        const page = {base, service, results, stored, filters}
        const root = make('div', {class: rule === null ? 'finding-preview' : 'finding-preview finding-details'})
        element.append(root)
        if (rule === null) drawList(root, models, page)
        else await drawDetails(root, models.find(model => model.rule === rule), page)
        return {filters: [], savable: false}
    }

    Object.assign(data, {findingLink})
    Object.assign(Piarun, {drawFindingPage})
}
