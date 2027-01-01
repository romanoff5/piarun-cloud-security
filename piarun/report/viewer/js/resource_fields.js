'use strict'
/* The lines of a resource: one for a field, several for a list, and notes between them. Which of them a page has can depend on the
 * resource ("when" and "unless" of a declaration). What it does not have is in "All fields", because shownPaths leaves it out.
 */
globalThis.Piarun ??= {}
{
    const {below, element, fieldValue, isEmpty, isObject, link, partPath, saysAll, shownValue, valueAt} = Piarun

    const labelled = (label, ...value) => label === undefined ? value : [`${label}: `, ...value]

    const hasContent = value => !isEmpty(value) && value !== false && value !== 0
    const haveContent = (paths, values) => [paths].flat().every(path => hasContent(valueAt(values, path)))
    const isShown = ({when, unless}, values) =>
        (when === undefined || haveContent(when, values)) && (unless === undefined || !haveContent(unless, values))

    const isList = value => !isEmpty(value) && typeof value === 'object'
    const isCountable = value => typeof value === 'number' || Array.isArray(value) || isObject(value)
    const countOf = value => typeof value === 'object' ? Object.keys(value).length : value

    const inList = (list, key, entry, number) => [number ? ', ' : null, Array.isArray(list) ? null : `${key}=`, shownValue(entry, 'samp')]

    /** What only a part of a line can be. {kind: its value}. name: that of the entry which the line is about. */
    const PARTS = {
        name: (part, where, name) => shownValue(name),
        named: ({type, name: path}, {values, resource, context}, name) => link({type, text: path && valueAt(values, path)}, name, resource, context),
        mark: ({path, text}, {values}) => [undefined, null, false].includes(valueAt(values, path)) ? null : text,
        count: (part, {values, resource, context}) => {
            const value = valueAt(values, part.path)
            return isCountable(value) ? shownValue(countOf(value)) : fieldValue({...part, kind: 'text'}, values, resource, context)
        },
        entries: ({path}, {values, resource, context}) => {
            const list = valueAt(values, path)
            return isList(list) ? Object.entries(list).flatMap(([key, entry], number) => inList(list, key, entry, number))
                : fieldValue({kind: 'text', path}, values, resource, context)
        },
    }

    const partValue = (part, values, resource, context, name) => Object.hasOwn(PARTS, part.kind)
        ? PARTS[part.kind](part, {values, resource, context}, name) : fieldValue(part, values, resource, context)

    const partsOf = (parts, values, resource, context, name) => parts.filter(part => isShown(part, values)).flatMap(part => [
        part.before, partValue(part, values, resource, context, name),
        part.path && isEmpty(valueAt(values, part.path)) ? null : part.after].flat())

    const isName = kind => ['name', 'named'].includes(kind)

    /** Whether the parts of a line can say something about an entry. Those without a path are about the entry itself. */
    const fits = (parts, entry) => parts !== undefined && (isList(entry) || parts.some(({kind, path}) => !isName(kind) && path === undefined))

    /** A link to the resource with this ID, and in brackets what some of its fields say. */
    function linkedEntry({link: type, also = []}, entry, resource, context) {
        const found = [...partPath(type, resource.places.values()), String(entry)].reduce(below, context.results)
        return [link({type}, entry, resource, context), ...also.length && found ? [
            ' (', ...also.flatMap((path, number) => [number ? ', ' : null, shownValue(valueAt(found, path))]), ')'] : []]
    }

    /** A line for each entry of a list or an object. The reasons for a gap name fields of the resource, and not those of an entry. */
    function eachLine({label, path, parts, fields, ...linked}, values, resource, context) {
        const list = valueAt(values, path), inside = {...context, rules: []}
        if (!isList(list)) return [element('li', {}, ...labelled(label, path === undefined
            ? shownValue(list) : fieldValue({kind: 'text', path}, values, resource, context)))]
        return Object.entries(list).map(([name, entry]) => element('li', {}, ...labelled(label, ...fits(parts, entry)
            ? [...partsOf(parts, entry, resource, inside, name), fields ? element('ul', {}, ...fieldLines(fields, entry, resource, inside)) : null]
            : linked.link ? linkedEntry(linked, entry, resource, context) : [shownValue(entry, 'samp')])))
    }

    /** [names up to a value, the value] of every value below an object. */
    const flatEntries = (value, names = []) => isList(value)
        ? Object.entries(value).flatMap(([name, inner]) => flatEntries(inner, [...names, name])) : [[names.join('.'), value]]

    function flatLines({path}, values, resource, context) {
        const value = valueAt(values, path)
        return isList(value) ? flatEntries(value).map(([name, inner]) => element('li', {}, ...labelled(name, shownValue(inner))))
            : [element('li', {}, fieldValue({kind: 'text', path}, values, resource, context))]
    }

    /** A part that a reader opens. Its content is made then, because there can be thousands of them on a page. */
    function closedPart(look, title, makeContent) {
        const part = element('details', {class: look}, element('summary', {}, title, ' ', element('span', {class: 'badge'}, 'Details')))
        part.addEventListener('toggle', () => part.open && part.childElementCount === 1 && part.append(makeContent()))
        return part
    }

    const LINES = {
        line: ({label, parts}, ...where) => [element('li', {}, ...labelled(label, ...partsOf(parts, ...where)))],
        each: eachLine,
        flat: flatLines,
        list: ({label, fields}, ...where) => [element('li', {}, `${label}:`, element('ul', {}, ...fieldLines(fields, ...where)))],
        document: ({label, path}, values, resource, context) => {
            const value = valueAt(values, path)
            return [element('li', {}, isEmpty(value) ? labelled(label, fieldValue({kind: 'text', path}, values, resource, context))
                : closedPart('resource-part', label, () => element('pre', {}, JSON.stringify(value, null, 2))))]
        },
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
        const list = valueAt(values, path), names = path === undefined ? [] : path.split('.')
        if (!isList(list)) return [names]
        const saysName = Array.isArray(list) || parts?.some(({kind}) => isName(kind))
        return Object.entries(list).flatMap(([name, entry]) => fits(parts, entry) && (saysName || isList(entry))
            ? [...parts, ...fields].flatMap(field => shownPaths(field, entry)).map(inside => [...names, name, ...inside])
            : Array.isArray(list) ? [[...names, name]] : [])
    }

    const SHOWN = {
        line: ({parts}, values) => parts.flatMap(part => shownPaths(part, values)),
        each: shownInEach,
        flat: ({path}) => [path.split('.')],
        list: ({fields}, values) => fields.flatMap(field => shownPaths(field, values)),
        note: () => [],
        name: () => [],
        named: () => [],
        count: ({path}, values) => typeof valueAt(values, path) === 'number' ? [path.split('.')] : [],
    }

    /** The paths, as lists of names, whose whole value these lines say. */
    function shownPaths(field, values) {
        if (!isShown(field, values)) return []
        if (Object.hasOwn(SHOWN, field.kind)) return SHOWN[field.kind](field, values)
        return saysAll(field) ? [field.path === undefined ? [] : field.path.split('.')] : []
    }

    Object.assign(Piarun, {fieldLines, isShown, labelled, shownPaths})
}
