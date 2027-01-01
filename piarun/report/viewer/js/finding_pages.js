'use strict'
/* Finding lists and checked items, with what needs attention first. Search and filters use the data of the open page. */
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
        const control = search ? make('input', {type: 'search', class: 'form-control'}) : make('select', {class: 'form-control'})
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

    const ORDER = ['flagged', 'incomplete', 'review', 'unverified', 'excepted', 'secure', 'not_applicable'], LEVELS = ['danger', 'warning']
    const rankOf = ({status, flagged, level}) => [flagged ? 0 : ORDER.indexOf(status), (LEVELS.indexOf(level) + LEVELS.length + 1) % (LEVELS.length + 1)]

    /** What needs attention comes first. Findings of the same rank keep the order of the results. */
    function byUrgency(one, other) {
        const [status, level] = rankOf(one), [otherStatus, otherLevel] = rankOf(other)
        return status - otherStatus || level - otherLevel
    }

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
        // Not "finding-count": after loading, a former script writes its own number into every element of that class.
        const count = make('p', {class: 'findings-shown', role: 'status'}), sorted = models.toSorted(byUrgency)
        const levels = [...new Set(['good', 'warning', 'review', 'danger', ...models.map(model => word(model.severity))])].filter(Boolean)
        function redraw() {
            const matches = Piarun.filterFindings(sorted, filters)
            count.textContent = `${matches.length} of ${models.length} shown`
            const message = record(saved) ? 'No findings match these filters.' : 'Findings are unavailable in the results.'
            list.replaceChildren(matches.length ? findingsTable(matches, base) : make('p', {class: 'finding-empty'},
                models.length || !record(saved) ? message : 'No findings were saved for this service.', !record(saved) ? valueOf(saved) : null))
        }
        filterControl(toolbar, filters, {key: 'query', title: 'Search findings', choices: null}, redraw)
        filterControl(toolbar, filters, {key: 'status', title: 'Finding status', choices: choices('All statuses', statuses)}, redraw)
        filterControl(toolbar, filters, {key: 'severity', title: 'Severity', choices: choices('All severities', levels)}, redraw)
        toolbar.append(count)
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

    /** The items of the open page under their types. page.items: [type, entry], all entries of a type together. */
    function showItems({items: open}, {results, stored}) {
        const result = document.createDocumentFragment()
        for (const [type, items] of Map.groupBy(open, ([name]) => name)) {
            const part = make('section', {class: 'finding-resource-group'},
                make('h3', {}, type ? make('samp', {}, type) : 'Other checked items'))
            for (const [, {row, match}] of items) part.append(checkedItem(row, match, {results, stored}))
            result.append(part)
        }
        return result
    }

    /** Gives the function that makes the files of the finding, or undefined. */
    async function drawItems(root, model, {results, stored, filters}) {
        const toolbar = make('div', {class: 'finding-toolbar'}), list = make('div')
        root.append(make('section', {class: 'finding-section'}, make('h2', {}, 'Checked items'), toolbar, list))
        if (!model.rows.length) {
            list.append(make('p', {}, Piarun.note('No individual checked items were saved.')))
            return
        }
        list.append(make('p', {}, 'Reading resource details…'))
        const groups = await data.findingResourceGroups(model.rows, results, stored)
        const all = [...groups].flatMap(([type, entries]) => entries.map(entry => [type, entry]))
        const turn = number => {
            filters.page = number
            redraw()
            toolbar.scrollIntoView()
        }
        const pagers = Piarun.isLong(all) ? ['above', 'below'].map(place => Piarun.pager(`checked items, ${place}`, turn)) : []
        function redraw() {
            const page = Piarun.pageOf(all.filter(([, entry]) => visibleItem(entry, filters)), filters.page ?? 0)
            list.replaceChildren(page.total ? showItems(page, {results, stored}) : make('p', {class: 'finding-empty'}, 'No checked items match these filters.'))
            for (const {show} of pagers) show(page)
        }
        const filtered = () => {
            filters.page = 0
            redraw()
        }
        filterControl(toolbar, filters, {key: 'query', title: 'Search checked items', choices: null}, filtered)
        filterControl(toolbar, filters, {key: 'outcome', title: 'Item outcome', choices: choices('All outcomes', kinds)}, filtered)
        if (pagers.length) {
            list.before(pagers[0].box)
            list.after(pagers[1].box)
        }
        redraw()
        return data.findingFile(model.rule, model.rows, groups)
    }

    async function drawDetails(root, model, page) {
        root.append(make('p', {class: 'finding-related'}, findingLink(page.base, 'Back to findings')))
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
        return drawItems(root, model, page)
    }

    async function drawFindingPage(path, element, results, stored, filters = {}) {
        const address = Piarun.findingAddress(path)
        if (!address) throw new Error('This address is not a finding page.')
        const {service, rule} = address, models = Piarun.findingModels(results, service), base = `services.${service}.findings`
        const page = {base, service, results, stored, filters}
        const root = make('div', {class: rule === null ? 'finding-page' : 'finding-page finding-detail-page'})
        element.append(root)
        if (rule === null) {
            drawList(root, models, page)
            return {filters: [], savable: false}
        }
        const file = await drawDetails(root, models.find(model => model.rule === rule), page)
        return {filters: [], savable: file !== undefined, file}
    }

    Object.assign(data, {findingLink})
    Object.assign(Piarun, {drawFindingPage})
}
