'use strict'
/* Which page a resource type gets. A type with a declaration is drawn here, every other one by the pages in Piarun.pages.
 * Piarun.resourceTypes has the declarations; the report writer makes that file from piarun/report/resource_types.
 *
 *   {name: path of the name, sections: [...], unread: [...]}
 *
 * A path names a field of the resource, with "." between the names. Each section and field has a kind, and no others exist:
 */
globalThis.Piarun ??= {}
{
    const {isObject} = Piarun

    const isText = value => typeof value === 'string' && value !== ''
    const isPath = value => isText(value) && value.split('.').every(isText)
    const isPageType = value => isPath(value) && value.startsWith('services.')
    const isSwitch = value => typeof value === 'boolean'
    const listOf = check => value => Array.isArray(value) && value.length > 0 && value.every(check)

    /** {kind: {property: check}}. A property with "?" can be left out; one that is not here is an error. */
    const FIELDS = {
        text: {label: isText, path: isPath},
        code: {label: isText, path: isPath},                              // an identifier, in the font of code
        choice: {label: isText, path: isPath, yes: isText, no: isText},   // a word for true and one for false
        present: {label: isText, path: isPath, yes: isText, no: isText},  // the collector leaves the field out if there is none
        place: {label: isText, path: isText},                             // not a field: the name behind this part of the address
        link: {label: isText, path: isPath, type: isPageType},            // the ID of a resource of another type in the same place
    }
    const SECTIONS = {
        fields: {title: isText, fields: listOf(isField)},
        document: {title: isText, path: isPath, 'optional?': isSwitch},   // closed. optional: no heading if there is none
        groups: {title: isText, path: isPath, count: isPath, fields: listOf(isField)},  // {name: [object with these fields]}
        tree: {title: isText},                                            // every field of the resource, under its own name
    }
    /** Why one of the fields has no value: a status that is not "complete", a list with its name, or null itself. */
    const UNREAD = {'status?': isPath, 'names?': isPath, fields: listOf(isPath)}

    /** What is wrong with the properties of an object, or null. */
    function mistake(object, checks) {
        const known = new Set(Object.keys(checks).map(name => name.replace('?', '')))
        const extra = Object.keys(object).find(name => !known.has(name))
        if (extra !== undefined) return `unknown property "${extra}"`
        const wrong = Object.entries(checks).find(([name, check]) => {
            const property = name.replace('?', '')
            return Object.hasOwn(object, property) ? !check(object[property]) : property === name
        })
        return wrong ? `missing or wrong property "${wrong[0].replace('?', '')}"` : null
    }

    function mistakeOfKind(value, kinds) {
        if (!isObject(value)) return 'not an object'
        const {kind, ...properties} = value
        if (!isText(kind) || !Object.hasOwn(kinds, kind)) return `unknown kind "${kind}"`
        const found = mistake(properties, kinds[kind])
        return found && `${found} of "${value.label ?? value.title ?? kind}"`
    }

    function isField(value) {
        return mistakeOfKind(value, FIELDS) === null
    }

    /** The first mistake in a declaration, or null. */
    function declarationMistake(declaration) {
        if (!isObject(declaration)) return 'not an object'
        const {name, sections, unread, ...others} = declaration
        if (Object.keys(others).length) return `unknown property "${Object.keys(others)[0]}"`
        if (!isPath(name)) return 'missing or wrong property "name"'
        if (!Array.isArray(sections) || !sections.length || !Array.isArray(unread)) return 'missing sections or rules for "unread"'
        const fields = sections.flatMap(section => Array.isArray(section?.fields) ? section.fields : [])
        return [...fields.map(field => mistakeOfKind(field, FIELDS)), ...sections.map(section => mistakeOfKind(section, SECTIONS)),
            ...unread.map(rule => isObject(rule) ? mistake(rule, UNREAD) : 'a rule for "unread" that is not an object')]
            .find(found => found !== null) ?? null
    }

    function declaredTypes(provider) {
        const all = Piarun.resourceTypes
        return isObject(all) && Object.hasOwn(all, provider) && isObject(all[provider]) ? all[provider] : {}
    }

    /** Whether this viewer draws the page of a type. Also if its declaration is broken: then the page says so. */
    const isDeclared = (provider, type) => Object.hasOwn(declaredTypes(provider), type)

    function declarationOf(provider, type) {
        const declaration = declaredTypes(provider)[type], wrong = declarationMistake(declaration)
        if (wrong !== null) throw new Error(`The description of this page is damaged: ${wrong}.`)
        return declaration
    }

    Object.assign(Piarun, {declarationMistake, declarationOf, isDeclared})
}
