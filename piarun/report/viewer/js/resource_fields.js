'use strict'
/* The lines of a resource: one for a field, several for a list, and notes between them. Which of them a page has can depend on the
 * resource ("when" and "unless" of a declaration). What it does not have is in "All fields", because shownPaths leaves it out.
 */
globalThis.Piarun ??= {}
{
    const {element, fieldValue, isEmpty, isObject, saysAll, shownValue, valueAt} = Piarun

    const labelled = (label, ...value) => label === undefined ? value : [`${label}: `, ...value]

    const hasContent = value => !isEmpty(value) && value !== false && value !== 0
    const isShown = ({when, unless}, values) => (when === undefined || hasContent(valueAt(values, when))) &&
        (unless === undefined || !hasContent(valueAt(values, unless)))

    const isList = value => !isEmpty(value) && typeof value === 'object'

    /** The value of a part. name: that of the entry which the line is about. */
    function partValue(part, values, resource, context, name) {
        if (part.kind === 'name') return shownValue(name)
        const list = valueAt(values, part.path)
        if (part.kind !== 'entries') return fieldValue(part, values, resource, context)
        if (!Array.isArray(list) || !list.length) return fieldValue({kind: 'text', path: part.path}, values, resource, context)
        return list.flatMap((entry, number) => [number ? ', ' : null, shownValue(entry, 'samp')])
    }

    const partsOf = (parts, values, resource, context, name) => parts.filter(part => isShown(part, values)).flatMap(part => [
        part.before, partValue(part, values, resource, context, name),
        part.path && isEmpty(valueAt(values, part.path)) ? null : part.after].flat())

    /** A line for each entry of a list or an object. The reasons for a gap name fields of the resource, and not those of an entry. */
    function eachLine({label, path, parts, fields}, values, resource, context) {
        const list = valueAt(values, path), inside = {...context, rules: []}
        if (!isList(list)) return [element('li', {}, ...labelled(label, fieldValue({kind: 'text', path}, values, resource, context)))]
        return Object.entries(list).map(([name, entry]) => element('li', {}, ...labelled(label, ...parts && isObject(entry)
            ? [...partsOf(parts, entry, resource, inside, name), fields ? element('ul', {}, ...fieldLines(fields, entry, resource, inside)) : null]
            : [shownValue(entry, 'samp')])))
    }

    const LINES = {
        line: ({label, parts}, ...where) => [element('li', {}, ...labelled(label, ...partsOf(parts, ...where)))],
        each: eachLine,
        list: ({label, fields}, ...where) => [element('li', {}, `${label}:`, element('ul', {}, ...fieldLines(fields, ...where)))],
        note: ({text}) => [element('li', {class: 'resource-note'}, text)],
    }

    /** The lines for some fields of an object, which is the resource or an entry in it. */
    function fieldLines(fields, values, resource, context) {
        return fields.filter(field => isShown(field, values)).flatMap(field => Object.hasOwn(LINES, field.kind)
            ? LINES[field.kind](field, values, resource, context)
            : [element('li', {}, ...labelled(field.label, fieldValue(field, values, resource, context)))])
    }

    /** What a list shows of its entries. An entry of an unexpected form stays in "All fields" if its name is not on the page. */
    function shownInEach({path, parts, fields = []}, values) {
        const list = valueAt(values, path), names = path.split('.')
        if (!isList(list)) return [names]
        return Object.entries(list).flatMap(([name, entry]) => parts && isObject(entry)
            ? [...parts, ...fields].flatMap(field => shownPaths(field, entry)).map(inside => [...names, name, ...inside])
            : Array.isArray(list) ? [[...names, name]] : [])
    }

    const SHOWN = {
        line: ({parts}, values) => parts.flatMap(part => shownPaths(part, values)),
        each: shownInEach,
        list: ({fields}, values) => fields.flatMap(field => shownPaths(field, values)),
        note: () => [],
        name: () => [],
    }

    /** The paths, as lists of names, whose whole value these lines say. */
    function shownPaths(field, values) {
        if (!isShown(field, values)) return []
        if (Object.hasOwn(SHOWN, field.kind)) return SHOWN[field.kind](field, values)
        return saysAll(field) ? [field.path.split('.')] : []
    }

    Object.assign(Piarun, {fieldLines, labelled, shownPaths})
}
