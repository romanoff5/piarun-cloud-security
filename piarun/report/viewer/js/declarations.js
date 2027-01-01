'use strict'
/* Which page a resource type gets. A type with a declaration is drawn here, every other one by the pages in Piarun.pages.
 * Piarun.resourceTypes has the declarations; the report writer makes that file from piarun/report/resource_types.
 *
 *   {name: path of the name, sections: [...], unread: [...]}
 *
 * A field with "when" is only there if the field of that path has content, one with "unless" only if it has none.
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
        date: {label: isText, path: isPath},                              // in the time of the reader. "All fields" has the original
        capital: {label: isText, path: isPath},                           // the first letter is a capital one
        scan: {label: isText, path: isPageType},                          // not of the resource: a value anywhere in the results
        line: {label: isText, parts: listOf(isPart)},                     // several values
        each: {'label?': isText, path: isPath, 'parts?': listOf(isPart), 'fields?': listOf(isField)},  // a line for each entry
        list: {label: isText, fields: listOf(isField)},                   // a label with fields below it
        note: {text: isText},                                             // what a reader has to know about the values
    }
    const CONDITION = {'when?': isPath, 'unless?': isPath}
    /** The parts of a line. after: left out if there is no value. */
    const PARTS = {
        name: {},                                                         // of the entry, if it is one of an object
        text: {path: isPath},
        code: {path: isPath},
        entries: {path: isPath},                                          // of a list, one after the other
    }
    const AROUND = {'before?': isText, 'after?': isText, ...CONDITION}
    const COLUMNS = {
        name: {label: isText},
        text: {label: isText, path: isPath},
        choice: {label: isText, path: isPath, yes: isText, no: isText},
    }
    const SECTIONS = {
        fields: {'title?': isText, fields: listOf(isField)},
        document: {title: isText, path: isPath, 'optional?': isSwitch},   // closed. optional: no heading if there is none
        groups: {title: isText, path: isPath, count: isPath, fields: listOf(isField)},  // {name: [object with these fields]}
        tree: {title: isText},                                            // every field of the resource, under its own name
        table: {title: isText, path: isPath, columns: listOf(isColumn)},  // a row for each entry, which is an object
        holders: {title: isText, path: isPath, label: isText, type: isPageType, policies: isPageType},  // who has an IAM policy
    }
    /** Why one of the fields has no value: a status that is not "complete" or one of "read", a list with its name, that it is empty
     *  although the cloud always has something there, or null, in place of the value or of an object around it. */
    const UNREAD = {'status?': isPath, 'read?': listOf(isText), 'names?': isPath, 'empty?': isSwitch, fields: listOf(isPath)}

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

    /** more: properties that every kind can have. */
    function mistakeOfKind(value, kinds, more = {}) {
        if (!isObject(value)) return 'not an object'
        const {kind, ...properties} = value
        if (!isText(kind) || !Object.hasOwn(kinds, kind)) return `unknown kind "${kind}"`
        const found = mistake(properties, {...kinds[kind], ...more})
        return found && `${found} of "${value.label ?? value.title ?? kind}"`
    }

    const mistakeOfField = value => mistakeOfKind(value, FIELDS, CONDITION)

    function isField(value) {
        return mistakeOfField(value) === null
    }

    function isPart(value) {
        return mistakeOfKind(value, PARTS, AROUND) === null
    }

    function isColumn(value) {
        return mistakeOfKind(value, COLUMNS) === null
    }

    /** The first mistake in a declaration, or null. */
    function declarationMistake(declaration) {
        if (!isObject(declaration)) return 'not an object'
        const {name, sections, unread, ...others} = declaration
        if (Object.keys(others).length) return `unknown property "${Object.keys(others)[0]}"`
        if (!isPath(name)) return 'missing or wrong property "name"'
        if (!Array.isArray(sections) || !sections.length || !Array.isArray(unread)) return 'missing sections or rules for "unread"'
        const fields = sections.flatMap(section => Array.isArray(section?.fields) ? section.fields : [])
        return [...fields.map(mistakeOfField), ...sections.map(section => mistakeOfKind(section, SECTIONS)),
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
