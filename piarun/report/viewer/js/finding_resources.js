'use strict'
/* Resource links and reusable declared resource sections for checked items. */
globalThis.Piarun ??= {}
{
    const {ancestors, own, record, reportPath, text} = Piarun.findingData
    const viewPath = path => `${path}.view`
    const basePath = path => path.slice(0, -'.view'.length)
    function typePatterns(results) {
        const types = new Set(Piarun.pagesOf(results).map(({path}) => path).filter(path => text(path) && path.startsWith('services.')))
        return [...types].sort((a, b) => b.length - a.length).map(type => ({type, parts: type.split('.')}))
            .filter(({parts}) => parts.every(text))
    }

    /** Each slot says whether the type can end at that boundary, without guessing where a dotted ID stops. */
    function typeMatches(type, path) {
        let boundaries = path.map((_, index) => index === 0)
        for (const part of type) {
            let earlier = false
            boundaries = path.map((name, index) => {
                if (index === 0) return false
                earlier ||= boundaries[index - 1]
                return part === 'id' ? earlier : boundaries[index - 1] && path[index - 1] === part
            })
        }
        return boundaries.some(Boolean)
    }

    async function readType(type, source, results) {
        const declared = Piarun.isDeclared(results.provider_code, type)
        try {
            const groups = await Piarun.groupsOf(type, source)
            const index = new Map()
            for (const {resources} of groups) {
                for (const resource of resources ?? []) index.set(basePath(resource.path), resource)
            }
            return {type, declared, index}
        } catch (error) {
            return {type, declared, error}
        }
    }

    function savedRoot(row) {
        const reported = reportPath(row.path)
        if (!text(reported)) return undefined
        const strictAncestor = path => isResourcePath(path) && reported.startsWith(`${path}.`)
        return row.cards.map(savedPath).find(path => isResourcePath(path) && (path === reported || strictAncestor(path))) ??
            row.observations.map(savedPath).find(strictAncestor)
    }

    const savedPath = entry => reportPath(own(entry, 'resource_path'))
    const isResourcePath = path => text(path) && path.split('.').length >= 4

    function* candidates(paths, choices) {
        for (const path of paths) {
            for (const group of choices) {
                const resource = group.index?.get(path)
                if (resource !== undefined) yield {...group, resource, path}
            }
        }
    }

    function identityMatch(identity, fields) {
        const pairs = [[own(identity, 'resource_id'), own(fields, 'id')], [own(identity, 'resource_arn'), own(fields, 'arn')]]
            .filter(pair => pair.every(text))
        return pairs.length ? pairs.every(([saved, actual]) => saved === actual) : undefined
    }

    function corroborated(matches, row, reported) {
        const identities = row.observations.filter(value => savedPath(value) === reported).map(value => own(value, 'resource_identity'))
            .filter(identity => [own(identity, 'resource_id'), own(identity, 'resource_arn')].some(text))
        const evidence = matches.map(match => ({match, checks: identities.map(identity => identityMatch(identity, match.resource.fields))}))
        const supported = evidence.filter(({checks}) => checks.includes(true))
        const eligible = supported.length ? supported : evidence.filter(({checks}) => !checks.length || checks.includes(undefined))
        return eligible.map(({match}) => match)
    }

    function resourceOf(row, choices, root) {
        const reported = reportPath(row.path), saved = root ? [root] : ancestors(reported)
        const available = [...candidates(saved, choices)]
        const matches = root ? available : corroborated(available, row, reported)
        if (matches.length === 1) return {...matches[0], setting: reported.slice(matches[0].path.length + 1)}
        const fallback = choices.find(group => group.error) ?? choices[0]
        return {...fallback, root, ambiguous: matches.length > 1, setting: root ? reported.slice(root.length + 1) : undefined}
    }

    /** A report can have more than one type of resource in the same finding. Each type is read once per page. */
    async function findingResourceGroups(rows, results, stored) {
        const patterns = typePatterns(results), source = Piarun.resourceSource(results, stored), read = new Map()
        const subjects = rows.map(row => {
            const root = savedRoot(row), target = root ?? reportPath(row.path)
            const path = text(target) ? target.split('.') : []
            return {row, root, types: patterns.filter(({parts}) => typeMatches(parts, path))}
        })
        for (const {types} of subjects) {
            for (const {type} of types) {
                if (!read.has(type)) read.set(type, await readType(type, source, results))
            }
        }
        const groups = new Map()
        for (const {row, root, types} of subjects) {
            const match = resourceOf(row, types.map(({type}) => read.get(type)), root)
            if (!groups.has(match.type)) groups.set(match.type, [])
            groups.get(match.type).push({row, match})
        }
        return groups
    }

    function hrefOf(path) {
        try {
            return Piarun.addressOf(path.split('.'))
        } catch {
            return null
        }
    }

    const ALL_FIELDS = {place: '', sections: []}  // For a type without a declaration: its key, and everything in "All fields".

    async function resourceParts(resource, {type, declared}, {results, stored}) {
        const declaration = declared ? Piarun.declarationOf(results.provider_code, type) : ALL_FIELDS
        const others = await Piarun.withOthers(results, declaration, [{places: [...resource.places], resources: [resource]}], stored)
        return [Piarun.element('p', {}, 'Resource name ', Piarun.resourceName(resource, declaration)),
            ...Piarun.resourceSections(resource, declaration, {rules: declaration.unread ?? [], ...others})]
    }

    /** The sections of the resource, when the reader opens them. The report server can take a moment. */
    function nestedResource(match, context) {
        const {element, note} = Piarun, {resource} = match
        const panel = element('details', {class: 'resource-section'}, element('summary', {}, 'Resource details'))
        panel.addEventListener('toggle', async () => {
            if (!panel.open || panel.childElementCount > 1) return
            const place = element('div', {}, element('p', {role: 'status'}, 'Loading the details…'))
            panel.append(place)
            try {
                place.replaceChildren(...(await resourceParts(resource, match, context)).filter(Boolean))
            } catch (error) {
                place.replaceChildren(element('p', {}, note('Resource details could not be displayed.', 'unread'), ' ', String(error.message)))
            }
        })
        return panel
    }

    function unavailable({type, error, ambiguous}, box) {
        const {element, note, shownValue} = Piarun
        const typeHref = type === undefined ? null : hrefOf(type)
        if (typeHref) box.append(element('p', {}, element('a', {href: typeHref}, 'Open resource type')))
        const problem = ambiguous ? 'The checked item could refer to more than one resource.' :
            error ? 'Resource details could not be read.' : 'No matching resource details were found.'
        box.append(element('p', {}, note(problem, 'unread'), error ? shownValue(error.message) : null))
        return box
    }

    function itemResource(match, context) {
        const {resource, root, setting} = match
        const {element, shownValue} = Piarun
        const box = element('div', {class: 'finding-item-resource'})
        const href = resource?.href ?? (root ? hrefOf(viewPath(root)) : null)
        if (href) box.append(element('p', {}, element('a', {href}, 'Open resource')))
        if (setting) box.append(element('p', {}, 'Checked setting ', element('samp', {}, setting)))
        if (!resource) return unavailable(match, box)
        if (record(resource.fields)) box.append(nestedResource(match, context))
        else box.append(element('p', {}, 'Saved resource data ', shownValue(resource.fields)))
        return box
    }

    Object.assign(Piarun.findingData, {findingResourceGroups, itemResource})
}
