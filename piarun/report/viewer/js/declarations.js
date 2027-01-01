'use strict'
/* Which page a resource type gets. A type with a declaration is drawn here, every other one by the pages in Piarun.pages.
 * Piarun.resourceTypes has the declarations; the report writer makes that file from piarun/report/resource_types.
 *
 *   {name: path of the name, or place: part of the address that is the name, sections: [...], unread: [...]}
 *
 *  Instead of a name, "single" is the title of a page about one object, which is the only resource of its type.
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

    /** type: of the other resource. name: path of a text for it, if the results do not have it. id: the ID is the text. */
    const LINK = {type: isPageType, 'name?': isPath, 'id?': isSwitch}

    /** {kind: {property: check}}. A property with "?" can be left out; one that is not here is an error. */
    const FIELDS = {
        text: {label: isText, path: isPath},
        code: {label: isText, path: isPath},                              // an identifier, in the font of code
        choice: {label: isText, path: isPath, yes: isText, no: isText},   // a word for true and one for false
        present: {label: isText, path: isPath, yes: isText, no: isText},  // the collector leaves the field out if there is none
        place: {label: isText, path: isText},                             // not a field: the name behind this part of the address
        home: {label: isText, path: isText, type: isPageType},            // like place, with the name of the resource that it is
        link: {label: isText, path: isPath, ...LINK},                     // the ID of a resource of another type in the same place
        date: {label: isText, path: isPath},                              // in the time of the reader. "All fields" has the original
        capital: {label: isText, path: isPath},                           // the first letter is a capital one
        scan: {label: isText, path: isPageType},                          // not of the resource: a value anywhere in the results
        line: {'label?': isText, parts: listOf(isPart)},                     // several values
        each: {'label?': isText, 'path?': isPath, 'parts?': listOf(isPart), 'fields?': listOf(isField),  // a line for each entry
            'link?': isPageType, 'also?': listOf(isPath)},                // the entries are IDs. also: fields of what they name
        flat: {path: isPath},                                             // a line for each value below it, with the names up to it
        list: {label: isText, fields: listOf(isField)},                   // a label with fields below it
        document: {label: isText, 'path?': isPath},                         // closed, as the section with this name
        note: {text: isText},                                             // what a reader has to know about the values
    }
    const isPaths = value => isPath(value) || listOf(isPath)(value)  // All of them have content.
    const CONDITION = {'when?': isPaths, 'unless?': isPaths}
    /** The parts of a line. after: left out if there is no value. Without a path: the entry itself. */
    const PARTS = {
        name: {},                                                         // of the entry, if it is one of an object
        text: {'path?': isPath},
        code: {'path?': isPath},
        entries: {path: isPath},                                          // one after the other, with their names if they have some
        named: {type: isPageType, 'name?': isPath},                       // a link to what the name of the entry is the ID of
        mark: {path: isPath, text: isText},                               // words that are only there if there is a value, and not false
        count: {path: isPath},                                            // the number of entries, or the number itself
        link: {'path?': isPath, ...LINK},
        choice: {path: isPath, yes: isText, no: isText},
        date: {path: isPath},
        capital: {path: isPath},
        place: {path: isPath},
    }
    const AROUND = {'before?': isText, 'after?': isText, ...CONDITION}
    const COLUMNS = {
        name: {label: isText},
        text: {label: isText, path: isPath},
        choice: {label: isText, path: isPath, yes: isText, no: isText},
    }
    const SECTIONS = {
        fields: {'title?': isText, 'count?': isPath, fields: listOf(isField)},  // count: a number, or a list whose entries count
        document: {title: isText, path: isPath, 'optional?': isSwitch},   // closed. optional: no heading if there is none
        groups: {title: isText, path: isPath, count: isPath, fields: listOf(isField)},  // {name: [object with these fields]}
        tree: {title: isText, 'path?': isPath},                           // every field of the resource or of a part, by its name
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
        const {name, place, single, sections, unread, ...others} = declaration
        if (Object.keys(others).length) return `unknown property "${Object.keys(others)[0]}"`
        const names = [[name, isPath], [place, isText], [single, isText]].filter(([value]) => value !== undefined)
        if (names.length !== 1 || !names.every(([value, check]) => check(value))) return 'missing or wrong property "name"'
        if (!Array.isArray(sections) || !sections.length || !Array.isArray(unread)) return 'missing sections or rules for "unread"'
        const fields = sections.flatMap(section => Array.isArray(section?.fields) ? section.fields : [])
        return [...fields.map(mistakeOfField), ...sections.map(section => mistakeOfKind(section, SECTIONS, CONDITION)),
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
